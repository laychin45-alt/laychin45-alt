import os
import stat
from pathlib import Path



WORKSPACE_ROOT = Path.cwd().resolve()

_DIRECTORY_FLAGS = (
    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
)
_ROOT_FD = os.open(str(WORKSPACE_ROOT), _DIRECTORY_FLAGS)


def _security_message(message):
    from core.localization import get_message, get_current_language
    return get_message(message, get_current_language())


def _security_error(message):
    return PermissionError(_security_message(message))




def _normalize_path(path):
    raw = str(path)
    if not raw or "\x00" in raw:
        raise ValueError(
            _security_message("SECURITY_PATH_INVALID")
        )

    supplied = Path(raw)
    candidate = supplied if supplied.is_absolute() else WORKSPACE_ROOT / supplied
    candidate = Path(os.path.abspath(candidate))

    try:
        relative = candidate.relative_to(WORKSPACE_ROOT)
    except ValueError:
        raise _security_error("SECURITY_PATH_OUTSIDE_WORKSPACE") from None

    return candidate, relative.parts


def _check_component_error(error, name, parent_fd):
    try:
        info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        if stat.S_ISLNK(info.st_mode):
            raise _security_error("SECURITY_SYMLINK_BLOCKED")
    except FileNotFoundError:
        pass
    raise error


def _open_directory_fd(path="."):
    _, parts = _normalize_path(path)
    current_fd = os.dup(_ROOT_FD)

    try:
        for part in parts:
            try:
                next_fd = os.open(part, _DIRECTORY_FLAGS, dir_fd=current_fd)
            except OSError as error:
                _check_component_error(error, part, current_fd)

            os.close(current_fd)
            current_fd = next_fd

        return current_fd
    except Exception:
        os.close(current_fd)
        raise


def _open_parent_fd(path):
    _, parts = _normalize_path(path)

    if not parts:
        raise IsADirectoryError(str(path))

    parent_fd = os.dup(_ROOT_FD)

    try:
        for part in parts[:-1]:
            try:
                next_fd = os.open(part, _DIRECTORY_FLAGS, dir_fd=parent_fd)
            except OSError as error:
                _check_component_error(error, part, parent_fd)

            os.close(parent_fd)
            parent_fd = next_fd

        return parent_fd, parts[-1]
    except Exception:
        os.close(parent_fd)
        raise


def open_file(path, flags, mode=0o666):
    """Open a regular workspace file without following symlinks."""
    parent_fd, name = _open_parent_fd(path)

    try:
        safe_flags = flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK

        try:
            file_fd = os.open(
                name, safe_flags, mode, dir_fd=parent_fd
            )
        except OSError as error:
            _check_component_error(error, name, parent_fd)

        try:
            info = os.fstat(file_fd)
            if not stat.S_ISREG(info.st_mode):
                raise PermissionError(
                    _security_message("SECURITY_PATH_INVALID")
                )
            return file_fd
        except Exception:
            os.close(file_fd)
            raise
    finally:
        os.close(parent_fd)


def stat_file(path):
    """Get regular-file metadata without following symlinks."""
    parent_fd, name = _open_parent_fd(path)

    try:
        info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)

        if stat.S_ISLNK(info.st_mode):
            raise _security_error("SECURITY_SYMLINK_BLOCKED")

        if not stat.S_ISREG(info.st_mode):
            raise IsADirectoryError(str(path))

        return info
    finally:
        os.close(parent_fd)


def unlink_file(path):
    """Remove a regular file relative to its opened parent directory."""
    parent_fd, name = _open_parent_fd(path)

    try:
        info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)

        if stat.S_ISLNK(info.st_mode):
            raise _security_error("SECURITY_SYMLINK_BLOCKED")

        if not stat.S_ISREG(info.st_mode):
            return False

        os.unlink(name, dir_fd=parent_fd)
        return True
    finally:
        os.close(parent_fd)


def list_directory(path="."):
    directory_fd = _open_directory_fd(path)

    try:
        return os.listdir(directory_fd)
    finally:
        os.close(directory_fd)


def make_directories(path, mode=0o777):
    """Create directories without following symlink components."""
    _, parts = _normalize_path(path)
    current_fd = os.dup(_ROOT_FD)

    try:
        for part in parts:
            try:
                next_fd = os.open(part, _DIRECTORY_FLAGS, dir_fd=current_fd)
            except FileNotFoundError:
                try:
                    os.mkdir(part, mode=mode, dir_fd=current_fd)
                except FileExistsError:
                    pass

                try:
                    next_fd = os.open(
                        part, _DIRECTORY_FLAGS, dir_fd=current_fd
                    )
                except OSError as error:
                    _check_component_error(error, part, current_fd)
            except OSError as error:
                _check_component_error(error, part, current_fd)

            os.close(current_fd)
            current_fd = next_fd

        return True
    finally:
        os.close(current_fd)

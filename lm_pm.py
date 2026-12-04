import argparse
import ctypes
import json
import os
import stat
import re
import shutil
import sys
from pathlib import Path

PACKAGE_DIR = Path.home() / ".lm" / "packages"
MANIFEST = "lm-package.json"
MAX_FILE_SIZE = 1024 * 1024


def valid_name(name):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,49}", name))


def _open_package_root(folder):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    return os.open(str(folder), flags)


def _open_directory_path(path, create=False):
    path = Path(path).expanduser().absolute()
    home = Path.home().absolute()

    # The user's home directory is the trusted production boundary.
    # Tests use a private temporary directory as their trusted boundary.
    if path == home or home in path.parents:
        base = home
    else:
        base = path.parent

    relative = path.relative_to(base)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC

    current_fd = os.open(str(base), flags)
    try:
        for part in relative.parts:
            try:
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(part, mode=0o700, dir_fd=current_fd)
                next_fd = os.open(part, flags, dir_fd=current_fd)

            os.close(current_fd)
            current_fd = next_fd

        result_fd = current_fd
        current_fd = None
        return result_fd
    finally:
        if current_fd is not None:
            os.close(current_fd)


def _entry_exists(parent_fd, name):
    try:
        os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def _rename_noreplace(source_name, destination_name, parent_fd):
    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, "renameat2", None)

    if renameat2 is None:
        raise NotImplementedError("Atomic no-replace rename is unavailable")

    renameat2.argtypes = [
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_uint,
    ]
    renameat2.restype = ctypes.c_int

    result = renameat2(
        parent_fd,
        os.fsencode(source_name),
        parent_fd,
        os.fsencode(destination_name),
        1,  # RENAME_NOREPLACE
    )
    if result != 0:
        error_number = ctypes.get_errno()
        raise OSError(
            error_number,
            os.strerror(error_number),
            destination_name,
        )


def _remove_tree_at(parent_fd, name):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC

    try:
        child_fd = os.open(name, flags, dir_fd=parent_fd)
    except NotADirectoryError:
        os.unlink(name, dir_fd=parent_fd)
        return
    except FileNotFoundError:
        return

    try:
        for entry in os.listdir(child_fd):
            info = os.stat(
                entry, dir_fd=child_fd, follow_symlinks=False
            )
            if stat.S_ISDIR(info.st_mode):
                _remove_tree_at(child_fd, entry)
            else:
                os.unlink(entry, dir_fd=child_fd)
    finally:
        os.close(child_fd)

    os.rmdir(name, dir_fd=parent_fd)


def _open_package_file(root_fd, relative):
    parts = relative.parts
    if not parts:
        raise ValueError("Invalid package file path")

    directory_fd = os.dup(root_fd)
    try:
        directory_flags = (
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )

        for part in parts[:-1]:
            next_fd = os.open(
                part, directory_flags, dir_fd=directory_fd
            )
            os.close(directory_fd)
            directory_fd = next_fd

        file_flags = (
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
        )
        file_fd = os.open(
            parts[-1], file_flags, dir_fd=directory_fd
        )

        try:
            info = os.fstat(file_fd)
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("Package entry is not a regular file")
            return file_fd, info
        except BaseException:
            os.close(file_fd)
            raise
    finally:
        os.close(directory_fd)


def load_manifest(folder, root_fd=None):
    owns_root_fd = root_fd is None

    if owns_root_fd:
        try:
            root_fd = _open_package_root(folder)
        except OSError as error:
            raise ValueError("Package folder not found") from error

    try:
        try:
            manifest_fd, manifest_info = _open_package_file(
                root_fd, Path(MANIFEST)
            )
        except OSError as error:
            raise ValueError(f"Missing or unsafe {MANIFEST}") from error

        if manifest_info.st_size > MAX_FILE_SIZE:
            os.close(manifest_fd)
            raise ValueError("Package manifest is too large")

        with os.fdopen(manifest_fd, "rb") as file:
            manifest_bytes = file.read(MAX_FILE_SIZE + 1)

        if len(manifest_bytes) > MAX_FILE_SIZE:
            raise ValueError("Package manifest is too large")

        data = json.loads(manifest_bytes.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Invalid package manifest")

        name = data.get("name")
        version = data.get("version")
        description = data.get("description", "")
        files = data.get("files")

        if not isinstance(name, str) or not valid_name(name):
            raise ValueError("Invalid package name")

        if not isinstance(version, str) or not version.strip():
            raise ValueError("Invalid package version")

        if not isinstance(description, str):
            raise ValueError("Invalid package description")

        if not isinstance(files, list) or not files:
            raise ValueError("Package files must be a non-empty list")

        checked_files = []
        seen_paths = set()

        for item in files:
            if not isinstance(item, str) or not item:
                raise ValueError("Invalid file entry")

            relative = Path(item)

            if (
                relative.is_absolute()
                or ".." in relative.parts
                or not relative.parts
                or "\\" in item
                or item != relative.as_posix()
                or item in seen_paths
            ):
                raise ValueError("Unsafe or duplicate package file path")

            seen_paths.add(item)

            if relative.suffix != ".tk":
                raise ValueError("Only .tk files are supported")

            try:
                file_fd, info = _open_package_file(root_fd, relative)
                os.close(file_fd)
            except (OSError, ValueError) as error:
                raise ValueError(
                    f"Invalid or missing package file: {item}"
                ) from error

            if info.st_size > MAX_FILE_SIZE:
                raise ValueError(f"Package file is too large: {item}")

            checked_files.append((folder / relative, relative))

        return name, version, description, checked_files

    finally:
        if owns_root_fd:
            os.close(root_fd)


def _open_or_create_subdirectory(parent_fd, name):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        return os.open(name, flags, dir_fd=parent_fd)
    except FileNotFoundError:
        os.mkdir(name, mode=0o700, dir_fd=parent_fd)
        return os.open(name, flags, dir_fd=parent_fd)


def _write_package_file(root_fd, relative, content):
    parts = relative.parts
    directory_fd = os.dup(root_fd)

    try:
        for part in parts[:-1]:
            next_fd = _open_or_create_subdirectory(directory_fd, part)
            os.close(directory_fd)
            directory_fd = next_fd

        flags = (
            os.O_WRONLY | os.O_CREAT | os.O_EXCL
            | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        file_fd = os.open(
            parts[-1], flags, 0o600, dir_fd=directory_fd
        )
        try:
            view = memoryview(content)
            while view:
                written = os.write(file_fd, view)
                if written <= 0:
                    raise OSError("Could not write package file")
                view = view[written:]
        finally:
            os.close(file_fd)
    finally:
        os.close(directory_fd)


def install(source):
    folder = Path(source).expanduser()

    try:
        root_fd = _open_package_root(folder)
    except OSError as error:
        raise ValueError("Package folder not found or unsafe") from error

    package_fd = None
    temporary_name = None
    temporary_created = False

    try:
        name, version, description, files = load_manifest(
            folder, root_fd=root_fd
        )

        package_fd = _open_directory_path(PACKAGE_DIR, create=True)
        destination_name = name

        if _entry_exists(package_fd, destination_name):
            raise ValueError(f"Package already installed: {name}")

        temporary_name = f".{name}.installing"
        if _entry_exists(package_fd, temporary_name):
            raise ValueError("Temporary installation path already exists")

        os.mkdir(temporary_name, mode=0o700, dir_fd=package_fd)
        temporary_created = True
        temporary_fd = os.open(
            temporary_name,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
            dir_fd=package_fd,
        )

        try:
            for _, relative in files:
                source_fd, _ = _open_package_file(root_fd, relative)
                source_file = os.fdopen(source_fd, "rb")
                source_fd = -1  # fdopen now owns and closes this descriptor.
                with source_file:
                    content = source_file.read(MAX_FILE_SIZE + 1)

                if len(content) > MAX_FILE_SIZE:
                    raise ValueError(
                        f"Package file is too large: {relative}"
                    )

                _write_package_file(temporary_fd, relative, content)

            metadata = {
                "name": name,
                "version": version,
                "description": description,
                "files": [str(relative) for _, relative in files],
            }
            manifest_content = json.dumps(
                metadata, indent=2, ensure_ascii=False
            ).encode("utf-8")
            _write_package_file(
                temporary_fd, Path(MANIFEST), manifest_content
            )
        finally:
            os.close(temporary_fd)

        if _entry_exists(package_fd, destination_name):
            raise ValueError(f"Package already installed: {name}")

        _rename_noreplace(
            temporary_name, destination_name, package_fd
        )
        temporary_name = None

        print(f"Installed {name} ({version})")
    except Exception:
        if package_fd is not None and temporary_created:
            try:
                _remove_tree_at(package_fd, temporary_name)
            except OSError:
                pass
        raise
    finally:
        if package_fd is not None:
            os.close(package_fd)
        os.close(root_fd)


def list_packages():
    try:
        package_fd = _open_directory_path(PACKAGE_DIR)
    except FileNotFoundError:
        print("No packages installed.")
        return

    try:
        names = sorted(
            name for name in os.listdir(package_fd)
            if not name.startswith(".")
        )

        found = False
        for name in names:
            try:
                folder_fd = os.open(
                    name,
                    os.O_RDONLY | os.O_DIRECTORY
                    | os.O_NOFOLLOW | os.O_CLOEXEC,
                    dir_fd=package_fd,
                )
            except OSError:
                print(f"{name}  [invalid package]")
                continue

            try:
                package_name, version, _, _ = load_manifest(
                    PACKAGE_DIR / name, root_fd=folder_fd
                )
                print(f"{package_name}  {version}")
                found = True
            except (ValueError, OSError, json.JSONDecodeError):
                print(f"{name}  [invalid package]")
            finally:
                os.close(folder_fd)

        if not found and not names:
            print("No packages installed.")
    finally:
        os.close(package_fd)


def show_info(name):
    if not valid_name(name):
        raise ValueError("Invalid package name")

    try:
        package_fd = _open_directory_path(PACKAGE_DIR)
    except FileNotFoundError as error:
        raise ValueError(f"Package not installed: {name}") from error

    try:
        try:
            folder_fd = os.open(
                name,
                os.O_RDONLY | os.O_DIRECTORY
                | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=package_fd,
            )
        except OSError as error:
            raise ValueError(f"Package not installed: {name}") from error

        try:
            package_name, version, description, files = load_manifest(
                PACKAGE_DIR / name, root_fd=folder_fd
            )
        finally:
            os.close(folder_fd)

        print("Name:", package_name)
        print("Version:", version)
        print("Description:", description)
        print("Files:")
        for _, relative in files:
            print(" -", relative)
    finally:
        os.close(package_fd)


def remove(name):
    if not valid_name(name):
        raise ValueError("Invalid package name")

    try:
        package_fd = _open_directory_path(PACKAGE_DIR)
    except FileNotFoundError as error:
        raise ValueError(f"Package not installed: {name}") from error

    try:
        try:
            folder_fd = os.open(
                name,
                os.O_RDONLY | os.O_DIRECTORY
                | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=package_fd,
            )
        except OSError as error:
            raise ValueError(f"Package not installed: {name}") from error
        else:
            os.close(folder_fd)

        _remove_tree_at(package_fd, name)
        print(f"Removed {name}")
    finally:
        os.close(package_fd)


def main():
    parser = argparse.ArgumentParser(
        description="LM LANGUAGE Package Manager"
    )

    commands = parser.add_subparsers(dest="command", required=True)

    install_parser = commands.add_parser("install")
    install_parser.add_argument("source")

    commands.add_parser("list")

    info_parser = commands.add_parser("info")
    info_parser.add_argument("name")

    remove_parser = commands.add_parser("remove")
    remove_parser.add_argument("name")

    commands.add_parser("search")

    online_install_parser = commands.add_parser("install-online")
    online_install_parser.add_argument("name")

    args = parser.parse_args()

    try:
        if args.command == "install":
            install(args.source)
        elif args.command == "list":
            list_packages()
        elif args.command == "info":
            show_info(args.name)
        elif args.command == "remove":
            remove(args.name)
        elif args.command == "search":
            from lm_online import search
            search()
        elif args.command == "install-online":
            from lm_online import install_online
            install_online(args.name)

    except (ValueError, OSError, json.JSONDecodeError) as error:
        print("LM Package Error:", error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

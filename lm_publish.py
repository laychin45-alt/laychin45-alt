import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import stat
from pathlib import Path, PurePosixPath

from lm_pm import (
    _open_package_root,
    _open_package_file,
    _open_or_create_subdirectory,
    _write_package_file,
    _rename_noreplace,
    _remove_tree_at,
)

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "registry"
INDEX = REGISTRY / "index.json"
MAX_FILE = 1024 * 1024
MAX_TOTAL = 5 * 1024 * 1024
NAME_RE = r"[a-z0-9][a-z0-9_-]{0,49}"
VERSION_RE = r"[0-9]+\.[0-9]+\.[0-9]+"




def _read_file_at(root_fd, relative, limit):
    try:
        file_fd, info = _open_package_file(
            root_fd, PurePosixPath(relative)
        )
    except (OSError, ValueError) as error:
        raise ValueError(f"Missing or unsafe package file: {relative}") from error

    if info.st_size > limit:
        os.close(file_fd)
        raise ValueError(f"File too large: {relative}")

    with os.fdopen(file_fd, "rb") as file:
        content = file.read(limit + 1)

    if len(content) > limit:
        raise ValueError(f"File too large: {relative}")
    return content


def _collect_tk_files(root_fd):
    found = set()
    directory_flags = (
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    )

    def walk(directory_fd, prefix=""):
        for entry in os.listdir(directory_fd):
            info = os.stat(
                entry, dir_fd=directory_fd, follow_symlinks=False
            )
            relative = f"{prefix}/{entry}" if prefix else entry

            if stat.S_ISLNK(info.st_mode):
                raise ValueError("Symbolic links are not allowed in package source")

            if stat.S_ISDIR(info.st_mode):
                child_fd = os.open(
                    entry, directory_flags, dir_fd=directory_fd
                )
                try:
                    walk(child_fd, relative)
                finally:
                    os.close(child_fd)
            elif stat.S_ISREG(info.st_mode):
                if entry.endswith(".tk"):
                    found.add(relative)
            else:
                raise ValueError(f"Invalid source entry: {relative}")

    walk(root_fd)
    return found


def publish(source):
    folder = Path(source).expanduser().resolve()

    try:
        source_fd = _open_package_root(folder)
    except OSError as error:
        raise ValueError("Package folder not found or unsafe") from error

    try:
        manifest_bytes = _read_file_at(
            source_fd, "lm-package.json", MAX_FILE
        )
        manifest = json.loads(manifest_bytes.decode("utf-8"))

        if not isinstance(manifest, dict):
            raise ValueError("Invalid manifest")

        name = manifest.get("name")
        version = manifest.get("version")
        description = manifest.get("description", "")
        files = manifest.get("files")

        if not isinstance(name, str) or not re.fullmatch(NAME_RE, name):
            raise ValueError("Invalid package name")
        if not isinstance(version, str) or not re.fullmatch(VERSION_RE, version):
            raise ValueError("Version must use x.y.z format")
        if not isinstance(description, str):
            raise ValueError("Invalid description")
        if not isinstance(files, list) or not files or len(files) > 100:
            raise ValueError("Invalid package file list")

        checked = []
        seen = set()
        total = len(manifest_bytes)

        for item in files:
            if not isinstance(item, str) or not item or len(item) > 200:
                raise ValueError("Invalid file entry")

            path = PurePosixPath(item)
            if (
                path.is_absolute()
                or path.suffix != ".tk"
                or item != path.as_posix()
                or any(part in ("", ".", "..") for part in item.split("/"))
                or any(
                    not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
                    for part in path.parts
                )
            ):
                raise ValueError("Unsafe package file path")

            if item in seen:
                raise ValueError("Duplicate file entry")
            seen.add(item)

            content = _read_file_at(source_fd, path, MAX_FILE)
            total += len(content)
            if total > MAX_TOTAL:
                raise ValueError("Package exceeds 5 MB")
            checked.append((item, content))

        if _collect_tk_files(source_fd) != seen:
            raise ValueError("Manifest file list does not match .tk files")

    finally:
        os.close(source_fd)

    try:
        registry_fd = _open_package_root(REGISTRY)
    except OSError as error:
        raise ValueError("Registry folder is missing or unsafe") from error

    lock_fd = None
    index_replaced = False
    package_parent_fd = None
    stage_fd = None
    stage_name = None
    stage_created = False
    final_created = False
    final_identity = None
    temp_index_name = None

    try:
        lock_flags = (
            os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
            | os.O_CLOEXEC | os.O_NONBLOCK
        )
        lock_fd = os.open('.publish.lock', lock_flags, 0o600, dir_fd=registry_fd)
        if not stat.S_ISREG(os.fstat(lock_fd).st_mode):
            os.close(lock_fd)
            lock_fd = None
            raise ValueError('Registry lock must be a regular file')
        fcntl.flock(lock_fd, fcntl.LOCK_EX)

        index_fd, index_info = _open_package_file(
            registry_fd, PurePosixPath(INDEX.name)
        )
        if index_info.st_size > MAX_FILE:
            os.close(index_fd)
            raise ValueError("Registry index is too large")

        with os.fdopen(index_fd, "rb") as index_file:
            index_bytes = index_file.read(MAX_FILE + 1)

        if len(index_bytes) > MAX_FILE:
            raise ValueError("Registry index is too large")

        index = json.loads(index_bytes.decode("utf-8"))
        if (
            not isinstance(index, dict)
            or index.get("registry") != "LAY MYO TECHNOLOGY"
            or not isinstance(index.get("packages"), dict)
        ):
            raise ValueError("Invalid registry index")

        packages = index["packages"]
        entry = packages.get(name, {
            "description": description,
            "latest": version,
            "versions": {},
        })

        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("versions", {}), dict)
        ):
            raise ValueError("Invalid existing package entry")

        versions = entry.setdefault("versions", {})
        if version in versions:
            raise ValueError("This package version already exists")

        relative = f"packages/{name}/{version}"
        hashes = {
            "lm-package.json": hashlib.sha256(manifest_bytes).hexdigest()
        }
        for item, content in checked:
            hashes[item] = hashlib.sha256(content).hexdigest()

        packages_fd = _open_or_create_subdirectory(
            registry_fd, "packages"
        )
        try:
            name_fd = _open_or_create_subdirectory(packages_fd, name)
        finally:
            os.close(packages_fd)

        package_parent_fd = name_fd

        stage_name = ".lm-publish-" + secrets.token_hex(12)
        os.mkdir(stage_name, mode=0o700, dir_fd=package_parent_fd)
        stage_created = True

        directory_flags = (
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        stage_fd = os.open(
            stage_name, directory_flags, dir_fd=package_parent_fd
        )

        _write_package_file(
            stage_fd, PurePosixPath("lm-package.json"), manifest_bytes
        )
        for item, content in checked:
            _write_package_file(
                stage_fd, PurePosixPath(item), content
            )

        stage_info = os.fstat(stage_fd)
        final_identity = (stage_info.st_dev, stage_info.st_ino)

        _rename_noreplace(
            stage_name, version, package_parent_fd
        )
        stage_created = False
        final_created = True

        versions[version] = {"path": relative, "files": hashes}
        old_latest = entry.get("latest")
        if (
            not isinstance(old_latest, str)
            or not re.fullmatch(VERSION_RE, old_latest)
            or tuple(map(int, version.split(".")))
            > tuple(map(int, old_latest.split(".")))
        ):
            entry["latest"] = version

        entry["description"] = description
        packages[name] = entry

        index_content = (
            json.dumps(index, indent=2, ensure_ascii=False) + "\n"
        ).encode("utf-8")

        temp_index_name = ".index-" + secrets.token_hex(12) + ".tmp"
        temp_flags = (
            os.O_WRONLY | os.O_CREAT | os.O_EXCL
            | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        temp_fd = os.open(
            temp_index_name, temp_flags, 0o600, dir_fd=registry_fd
        )
        try:
            view = memoryview(index_content)
            while view:
                written = os.write(temp_fd, view)
                if written <= 0:
                    raise OSError("Could not write registry index")
                view = view[written:]
            os.fsync(temp_fd)
        finally:
            os.close(temp_fd)

        os.rename(
            temp_index_name,
            INDEX.name,
            src_dir_fd=registry_fd,
            dst_dir_fd=registry_fd,
        )
        temp_index_name = None
        index_replaced = True
        try:
            os.fsync(registry_fd)
        except OSError as error:
            print(f'Warning: registry directory sync failed: {error}')

    except Exception:
        if final_created and not index_replaced and package_parent_fd is not None:
            try:
                current = os.stat(
                    version,
                    dir_fd=package_parent_fd,
                    follow_symlinks=False,
                )
                if final_identity == (current.st_dev, current.st_ino):
                    _remove_tree_at(package_parent_fd, version)
            except OSError:
                pass
        raise

    finally:
        if temp_index_name is not None:
            try:
                os.unlink(temp_index_name, dir_fd=registry_fd)
            except OSError:
                pass

        if stage_created and package_parent_fd is not None:
            try:
                _remove_tree_at(package_parent_fd, stage_name)
            except OSError:
                pass

        if stage_fd is not None:
            os.close(stage_fd)
        if package_parent_fd is not None:
            os.close(package_parent_fd)
        if lock_fd is not None:
            os.close(lock_fd)
        os.close(registry_fd)

    print(f"Published {name} ({version})")
    print(f"Registry path: {relative}")


def main():
    parser = argparse.ArgumentParser(description="LM LANGUAGE Package Publisher")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("publish")
    command.add_argument("source")
    args = parser.parse_args()

    try:
        publish(args.source)
    except Exception as error:
        parser.exit(1, f"LM Publisher Error: {error}\n")


if __name__ == "__main__":
    main()

import os

from .path_security import open_file, stat_file, unlink_file
from core.localization import get_message, get_current_language
from core.memory_guard import reserve_file_read
from core import resource_manager

MAX_FILE_SIZE = 20 * 1024 * 1024


def _check_size(size):
    limit_bytes = resource_manager.get_current_limits().file_size_bytes

    if MAX_FILE_SIZE != resource_manager.FREE_LIMITS.file_size_bytes:
        limit_bytes = MAX_FILE_SIZE

    if size > limit_bytes:
        limit = max(1, limit_bytes // (1024 * 1024))
        raise ValueError(
            get_message(
                "FILE_SIZE_LIMIT_EXCEEDED",
                get_current_language(),
                limit=limit
            )
        )


def exists(path):
    try:
        stat_file(path)
        return True
    except (FileNotFoundError, IsADirectoryError):
        return False


def read(path):
    fd = open_file(path, os.O_RDONLY)

    with os.fdopen(fd, "rb") as file:
        limit_bytes = resource_manager.get_current_limits().file_size_bytes

        if MAX_FILE_SIZE != resource_manager.FREE_LIMITS.file_size_bytes:
            limit_bytes = MAX_FILE_SIZE

        data = file.read(limit_bytes + 1)

    _check_size(len(data))
    reserve_file_read(len(data))
    return data.decode("utf-8")


def write(path, content):
    data = str(content).encode("utf-8")
    _check_size(len(data))

    fd = open_file(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    )

    with os.fdopen(fd, "wb") as file:
        file.write(data)

    return True


def append(path, content):
    data = str(content).encode("utf-8")

    fd = open_file(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_APPEND
    )

    with os.fdopen(fd, "ab") as file:
        current_size = os.fstat(file.fileno()).st_size
        _check_size(current_size + len(data))
        file.write(data)

    return True


def delete(path):
    try:
        return unlink_file(path)
    except FileNotFoundError:
        return False


def size(path):
    return stat_file(path).st_size


FILE_FUNCTIONS = {
    "exists": exists,
    "read": read,
    "write": write,
    "append": append,
    "delete": delete,
    "size": size,
}

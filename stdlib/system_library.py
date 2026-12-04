import sys
from datetime import datetime

from .path_security import (
    WORKSPACE_ROOT,
    list_directory,
    make_directories,
)


def platform():
    return sys.platform


def python_version():
    return sys.version.split()[0]


def cwd():
    return str(WORKSPACE_ROOT)


def list_dir(path="."):
    return sorted(list_directory(path))


def make_dir(path):
    return make_directories(path)


def time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


SYSTEM_FUNCTIONS = {
    "platform": platform,
    "python_version": python_version,
    "cwd": cwd,
    "list_dir": list_dir,
    "make_dir": make_dir,
    "time": time,
}

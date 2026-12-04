from core.localization import get_message, get_current_language
from core import resource_manager

MAX_FILE_READ_BUDGET = 50 * 1024 * 1024

# Backward-compatible accounting for calls outside interpreter execution.
_file_read_total = 0


def _memory_budget_error(limit_bytes):
    if limit_bytes >= 1024 * 1024:
        limit = f"{limit_bytes // (1024 * 1024)} MB"
    elif limit_bytes >= 1024:
        limit = f"{limit_bytes // 1024} KB"
    else:
        limit = f"{limit_bytes} bytes"

    return MemoryError(
        get_message(
            "MEMORY_BUDGET_EXCEEDED",
            get_current_language(),
            limit=limit,
        )
    )


def reset_memory_budget():
    global _file_read_total

    context = resource_manager.get_current_context()
    if context is not None:
        context.usage.file_read_bytes = 0
    else:
        _file_read_total = 0


def reserve_file_read(size):
    global _file_read_total

    if type(size) is not int or size < 0:
        raise ValueError("Invalid file read size.")

    context = resource_manager.get_current_context()

    if context is not None:
        limit = context.limits.file_read_budget_bytes
        try:
            return resource_manager.reserve_file_read(size)
        except MemoryError:
            raise _memory_budget_error(limit) from None

    if _file_read_total + size > MAX_FILE_READ_BUDGET:
        raise _memory_budget_error(MAX_FILE_READ_BUDGET)

    _file_read_total += size
    return _file_read_total


def get_file_read_total():
    context = resource_manager.get_current_context()

    if context is not None:
        return context.usage.file_read_bytes

    return _file_read_total

"""Central resource policies and per-execution usage accounting."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, fields


MiB = 1024 * 1024


class ResourceLimitError(RuntimeError):
    """Raised when an execution resource limit is exceeded."""


@dataclass(frozen=True)
class ResourceLimits:
    execution_instructions: int
    function_recursion: int
    file_size_bytes: int
    file_read_budget_bytes: int
    list_items: int
    dict_items: int
    string_length: int
    logical_data_bytes: int

    def __post_init__(self):
        for item in fields(self):
            value = getattr(self, item.name)
            if type(value) is not int or value < 0:
                raise ValueError(f"Invalid resource limit: {item.name}.")


FREE_LIMITS = ResourceLimits(
    execution_instructions=100_000,
    function_recursion=100,
    file_size_bytes=20 * MiB,
    file_read_budget_bytes=50 * MiB,
    list_items=100_000,
    dict_items=100_000,
    string_length=1_000_000,
    logical_data_bytes=10 * MiB,
)

_PROFILES = {
    "FREE": FREE_LIMITS,
}


@dataclass
class ResourceUsage:
    execution_instructions: int = 0
    function_recursion_depth: int = 0
    file_read_bytes: int = 0


@dataclass
class ResourceContext:
    profile: str
    limits: ResourceLimits
    usage: ResourceUsage = field(default_factory=ResourceUsage)


_CURRENT_CONTEXT = ContextVar("lm_resource_context", default=None)


def get_limits(profile="FREE"):
    """Return an immutable policy for a supported host-selected profile."""
    name = str(profile).upper()
    try:
        return _PROFILES[name]
    except KeyError:
        raise ValueError(f"Unsupported resource profile: {name}") from None


def get_current_context():
    return _CURRENT_CONTEXT.get()


def get_current_limits():
    context = get_current_context()
    return context.limits if context is not None else FREE_LIMITS


@contextmanager
def resource_scope(profile=None):
    """Create one resource context; nested executions share the outer context."""
    current = get_current_context()

    if current is not None:
        if profile is not None and str(profile).upper() != current.profile:
            raise RuntimeError("Cannot change resource profile during execution.")
        yield current
        return

    selected = str(profile or "FREE").upper()
    context = ResourceContext(selected, get_limits(selected))
    token = _CURRENT_CONTEXT.set(context)

    try:
        yield context
    finally:
        _CURRENT_CONTEXT.reset(token)


def _require_context():
    context = get_current_context()
    if context is None:
        raise RuntimeError("Resource accounting requires an active execution scope.")
    return context


def consume_instructions(amount=1):
    if type(amount) is not int or amount < 0:
        raise ValueError("Invalid instruction amount.")

    context = _require_context()
    context.usage.execution_instructions += amount

    if context.usage.execution_instructions > context.limits.execution_instructions:
        raise ResourceLimitError("EXECUTION_LIMIT_EXCEEDED")


def enter_function():
    context = _require_context()

    if context.usage.function_recursion_depth >= context.limits.function_recursion:
        raise ResourceLimitError("RECURSION_LIMIT_EXCEEDED")

    context.usage.function_recursion_depth += 1


def leave_function():
    context = _require_context()

    if context.usage.function_recursion_depth <= 0:
        raise RuntimeError("Function recursion accounting underflow.")

    context.usage.function_recursion_depth -= 1


def reserve_file_read(size):
    if type(size) is not int or size < 0:
        raise ValueError("Invalid file read size.")

    context = _require_context()
    new_total = context.usage.file_read_bytes + size

    if new_total > context.limits.file_read_budget_bytes:
        raise MemoryError("MEMORY_BUDGET_EXCEEDED")

    context.usage.file_read_bytes = new_total
    return new_total


def get_usage():
    context = get_current_context()
    if context is None:
        return ResourceUsage()
    return ResourceUsage(
        execution_instructions=context.usage.execution_instructions,
        function_recursion_depth=context.usage.function_recursion_depth,
        file_read_bytes=context.usage.file_read_bytes,
    )

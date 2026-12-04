from core.localization import get_message, get_current_language
from core import resource_manager
MAX_LIST_ITEMS = 100_000
MAX_DICT_ITEMS = 100_000
MAX_STRING_LENGTH = 1_000_000
MAX_LOGICAL_DATA_BYTES = 10 * 1024 * 1024



def _memory_error(key):
    return MemoryError(get_message(key, get_current_language()))


def validate_value(value, seen=None, replacements=None):
    if replacements and id(value) in replacements:
        value = replacements[id(value)]

    if seen is None:
        seen = set()

    if isinstance(value, str):
        if len(value) > resource_manager.get_current_limits().string_length:
            raise _memory_error("STRING_LENGTH_LIMIT_EXCEEDED")
        return

    if isinstance(value, (list, tuple)):
        if len(value) > resource_manager.get_current_limits().list_items:
            raise _memory_error("LIST_ITEM_LIMIT_EXCEEDED")
        if id(value) in seen:
            return
        seen.add(id(value))
        for item in value:
            validate_value(item, seen, replacements)
        return

    if isinstance(value, dict):
        if len(value) > resource_manager.get_current_limits().dict_items:
            raise _memory_error("DICT_ITEM_LIMIT_EXCEEDED")
        if id(value) in seen:
            return
        seen.add(id(value))
        for key, item in value.items():
            validate_value(key, seen, replacements)
            validate_value(item, seen, replacements)


def logical_size(value, seen=None, replacements=None):
    if replacements and id(value) in replacements:
        value = replacements[id(value)]
    if seen is None:
        seen = set()

    if isinstance(value, (list, tuple, dict)):
        if id(value) in seen:
            return 0
        seen.add(id(value))

    if isinstance(value, str):
        return len(value.encode("utf-8"))

    if isinstance(value, (int, float, bool)) or value is None:
        return 8

    if isinstance(value, (list, tuple)):
        return 8 + sum(logical_size(item, seen, replacements) for item in value)

    if isinstance(value, dict):
        return 8 + sum(
            logical_size(key, seen, replacements) + logical_size(item, seen, replacements)
            for key, item in value.items()
        )

    return len(str(value).encode("utf-8"))


def validate_workspace(variables, name=None, value=None, replacements=None):
    validate_value(value, replacements=replacements) if name is not None else None

    total = 0
    seen = set()

    for key, item in variables.items():
        current = value if name == key else item
        validate_value(current, replacements=replacements)
        total += logical_size(current, seen, replacements)

    if name is not None and name not in variables:
        total += logical_size(value, seen, replacements)

    if total > resource_manager.get_current_limits().logical_data_bytes:
        raise _memory_error("LOGICAL_DATA_BUDGET_EXCEEDED")

    return total


def _restore_candidate_value(value, reverse, seen):
    original = reverse.get(id(value))

    if isinstance(value, (list, dict)) and isinstance(original, type(value)):
        _commit_candidate(original, value, reverse, seen)
        return original

    if isinstance(value, tuple):
        restored = tuple(
            _restore_candidate_value(item, reverse, seen)
            for item in value
        )
        if isinstance(original, tuple) and len(original) == len(restored):
            if all(a is b for a, b in zip(original, restored)):
                return original
        return restored

    return value


def _commit_candidate(original, candidate, reverse, seen=None):
    if seen is None:
        seen = set()

    pair = (id(original), id(candidate))
    if pair in seen:
        return original
    seen.add(pair)

    if isinstance(original, list):
        updated = [
            _restore_candidate_value(item, reverse, seen)
            for item in candidate
        ]
        original[:] = updated

    elif isinstance(original, dict):
        updated = [
            (
                _restore_candidate_value(key, reverse, seen),
                _restore_candidate_value(value, reverse, seen)
            )
            for key, value in candidate.items()
        ]
        original.clear()
        original.update(updated)

    return original


def guarded_mutation(variables, target, operation):
    import copy

    if not isinstance(target, (list, dict)):
        raise TypeError("List or Dictionary required")

    preflight_workspace = variables.copy()
    preflight_workspace[object()] = target
    validate_workspace(preflight_workspace)

    memo = {}
    candidate = copy.deepcopy(target, memo)
    operation(candidate)

    workspace = variables.copy()
    workspace[object()] = candidate
    validate_workspace(workspace, replacements=memo)

    original_objects = {}

    def collect_originals(value, seen=None):
        if seen is None:
            seen = set()
        if id(value) in seen:
            return
        seen.add(id(value))

        if isinstance(value, (list, dict, tuple)):
            original_objects[id(value)] = value
            if isinstance(value, dict):
                for key, item in value.items():
                    collect_originals(key, seen)
                    collect_originals(item, seen)
            else:
                for item in value:
                    collect_originals(item, seen)

    collect_originals(target)
    for value in variables.values():
        collect_originals(value)

    reverse = {
        id(cloned): original_objects[original_id]
        for original_id, cloned in memo.items()
        if original_id in original_objects
    }

    committed = set()
    for original_id, cloned in memo.items():
        original = original_objects.get(original_id)
        if isinstance(original, (list, dict)) and isinstance(cloned, type(original)):
            _commit_candidate(original, cloned, reverse, committed)

    return target

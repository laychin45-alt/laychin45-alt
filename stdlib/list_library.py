def _check_list(items):
    if not isinstance(items, list):
        raise TypeError("List အမျိုးအစား လိုအပ်သည်")
    return items


def append(items, value):
    items = _check_list(items)
    items.append(value)
    return items


def remove(items, value):
    items = _check_list(items)
    items.remove(value)
    return items


def sort(items):
    return sorted(_check_list(items))


def reverse(items):
    return list(reversed(_check_list(items)))


def count(items, value):
    return _check_list(items).count(value)


def contains(items, value):
    return value in _check_list(items)


def index(items, value):
    return _check_list(items).index(value)


def sum_list(items):
    return sum(_check_list(items))


def max_list(items):
    return max(_check_list(items))


def min_list(items):
    return min(_check_list(items))


LIST_FUNCTIONS = {
    "append": append,
    "remove": remove,
    "sort": sort,
    "reverse": reverse,
    "count": count,
    "contains": contains,
    "index": index,
    "sum": sum_list,
    "max": max_list,
    "min": min_list,
}

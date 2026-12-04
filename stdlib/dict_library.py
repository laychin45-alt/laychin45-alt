def _check_dict(data):
    if not isinstance(data, dict):
        raise TypeError("Dictionary အမျိုးအစား လိုအပ်သည်")
    return data


def keys(data):
    return list(_check_dict(data).keys())


def values(data):
    return list(_check_dict(data).values())


def get(data, key, default=None):
    return _check_dict(data).get(key, default)


def update(data, key, value):
    data = _check_dict(data)
    data[key] = value
    return data


def remove(data, key):
    data = _check_dict(data)
    if key not in data:
        raise KeyError(key)
    del data[key]
    return data


def contains(data, key):
    return key in _check_dict(data)


def length(data):
    return len(_check_dict(data))


def merge(data1, data2):
    if not isinstance(data1, dict) or not isinstance(data2, dict):
        raise TypeError("Dictionary ၂ ခု လိုအပ်သည်")
    result = data1.copy()
    result.update(data2)
    return result


DICT_FUNCTIONS = {
    "keys": keys,
    "values": values,
    "get": get,
    "update": update,
    "remove": remove,
    "contains": contains,
    "length": length,
    "merge": merge,
}

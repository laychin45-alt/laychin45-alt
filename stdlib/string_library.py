def string_length(text):
    return len(str(text))

def upper(text):
    return str(text).upper()

def lower(text):
    return str(text).lower()

def replace(text, old, new):
    return str(text).replace(str(old), str(new))

def contains(text, part):
    return str(part) in str(text)

def find(text, part):
    return str(text).find(str(part))

def startswith(text, prefix):
    return str(text).startswith(str(prefix))

def endswith(text, suffix):
    return str(text).endswith(str(suffix))

def split(text, separator):
    return str(text).split(str(separator))

def slice_text(text, start, end):
    return str(text)[int(start):int(end)]

STRING_FUNCTIONS = {
    "length": string_length,
    "upper": upper,
    "lower": lower,
    "replace": replace,
    "contains": contains,
    "find": find,
    "startswith": startswith,
    "endswith": endswith,
    "split": split,
    "slice": slice_text,
}

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from stdlib.path_security import open_file

LANGUAGE_DIR = Path(__file__).resolve().parent.parent / "languages"
DEFAULT_LANGUAGE = "en"


@lru_cache(maxsize=128)
def _load_messages(language_code):
    if not isinstance(language_code, str):
        return {}

    if not re.fullmatch(r"[A-Za-z0-9_-]+", language_code):
        return {}

    file_path = LANGUAGE_DIR / f"{language_code}.json"

    try:
        file_fd = open_file(file_path, os.O_RDONLY)
        with os.fdopen(file_fd, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError, ValueError):
        return {}

    messages = data.get("messages", {})
    return messages if isinstance(messages, dict) else {}


def get_message(message_id, language_code=DEFAULT_LANGUAGE, **params):
    messages = _load_messages(language_code)
    template = messages.get(message_id)

    if not isinstance(template, str):
        template = _load_messages(DEFAULT_LANGUAGE).get(message_id)

    if not isinstance(template, str):
        return f"[{message_id}]"

    try:
        return template.format(**params)
    except (KeyError, ValueError, IndexError):
        return template


def clear_language_cache():
    _load_messages.cache_clear()


_current_language = DEFAULT_LANGUAGE


def set_current_language(language_code):
    global _current_language
    if not isinstance(language_code, str):
        raise ValueError("Invalid language code")
    _current_language = language_code


def get_current_language():
    return _current_language

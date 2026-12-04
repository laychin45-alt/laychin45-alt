import json
import os
import re
from pathlib import Path
from core.registry import get_translation_map
from stdlib.path_security import open_file

LANGUAGE_DIR = Path(__file__).parent / "languages"


def load_language(language_code):
    if not isinstance(language_code, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,32}", language_code
    ):
        raise ValueError("Invalid language code")

    file_path = LANGUAGE_DIR / f"{language_code}.json"

    try:
        file_fd = open_file(file_path, os.O_RDONLY)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"Language pack not found: {language_code}"
        ) from None

    with os.fdopen(file_fd, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict) or not isinstance(data.get("keywords"), dict):
        raise ValueError("Invalid language pack")

    return data


def translate_source(source, language_code):
    load_language(language_code)

    keywords = get_translation_map(language_code, "my")

    result = []
    i = 0

    while i < len(source):
        char = source[i]

        # Preserve string literals
        if char in ('"', "'"):
            quote = char
            result.append(char)
            i += 1

            while i < len(source):
                current = source[i]
                result.append(current)
                i += 1

                if current == "\\" and i < len(source):
                    result.append(source[i])
                    i += 1
                    continue

                if current == quote:
                    break

        # Preserve comments
        elif char == "#":
            while i < len(source) and source[i] != "\n":
                result.append(source[i])
                i += 1

        # Translate ASCII identifiers
        elif char.isascii() and (char.isalpha() or char == "_"):
            start = i

            while i < len(source):
                current = source[i]

                if current.isascii() and (
                    current.isalnum() or current == "_"
                ):
                    i += 1
                else:
                    break

            word = source[start:i]
            result.append(keywords.get(word, word))

        else:
            result.append(char)
            i += 1

    return "".join(result)


if __name__ == "__main__":
    test_code = (
        'let name = "print is a word"\n'
        'print(name)\n'
        '# print should stay unchanged'
    )

    translated = translate_source(test_code, "en")

    print("Original:")
    print(test_code)

    print("\nTranslated:")
    print(translated)

import json
from pathlib import Path

LANGUAGE_DIR = Path(__file__).parent / "languages"


def load_language(language_code):
    file_path = LANGUAGE_DIR / f"{language_code}.json"

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Language pack not found: {language_code}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data.get("keywords"), dict):
        raise ValueError("Invalid language pack")

    return data


def translate_source(source, language_code):
    language = load_language(language_code)
    keywords = language["keywords"]

    result = []
    i = 0

    while i < len(source):
        char = source[i]

        # စာသားအတွင်းရှိ စကားလုံးများကို မပြောင်းပါ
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

        # # ဖြင့် စသော မှတ်ချက်များကို မပြောင်းပါ
        elif char == "#":
            while i < len(source) and source[i] != "\n":
                result.append(source[i])
                i += 1

        # English keyword များကိုသာ ဘာသာပြန်ပါ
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

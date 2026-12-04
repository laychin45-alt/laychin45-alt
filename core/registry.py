import json
import os
import re
from pathlib import Path
from stdlib.path_security import open_file

CORE_DIR = Path(__file__).parent
COMMANDS_FILE = CORE_DIR / "commands.json"
REQUIRED_LANGUAGES = ("en", "my")


def load_commands():
    try:
        file_fd = open_file(COMMANDS_FILE, os.O_RDONLY)
        with os.fdopen(file_fd, "r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in commands.json: {error}"
        ) from error

    if not isinstance(data, dict):
        raise ValueError("Registry must be a JSON object")

    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("Registry version is missing or invalid")

    commands = data.get("commands")
    if not isinstance(commands, dict) or not commands:
        raise ValueError("Invalid or empty command registry")

    for command_id, translations in commands.items():
        if not isinstance(command_id, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", command_id):
            raise ValueError(f"Invalid command ID: {command_id!r}")

        if not isinstance(translations, dict) or not translations:
            raise ValueError(
                f"Invalid translations for command '{command_id}'"
            )

        for language_code, word in translations.items():
            if not isinstance(language_code, str) or not language_code.strip():
                raise ValueError(
                    f"Invalid language code in '{command_id}'"
                )

            if not isinstance(word, str) or not word.strip():
                raise ValueError(
                    f"Empty or invalid translation: "
                    f"{command_id} ({language_code})"
                )

    return data


def get_command(command_id, language_code):
    data = load_commands()
    command = data["commands"].get(command_id)

    if command is None:
        raise KeyError(f"Unknown command ID: {command_id}")

    if language_code not in command:
        raise KeyError(
            f"Missing language '{language_code}' "
            f"for command '{command_id}'"
        )

    return command[language_code]


def validate_language(language_code):
    data = load_commands()
    missing = []

    for command_id, translations in data["commands"].items():
        if language_code not in translations:
            missing.append(command_id)

    return missing


def get_translation_map(source_language, target_language="my"):
    data = load_commands()
    translations = {}

    for command_id, languages in data["commands"].items():
        if source_language not in languages:
            raise KeyError(
                f"Missing language '{source_language}' "
                f"for command '{command_id}'"
            )

        if target_language not in languages:
            raise KeyError(
                f"Missing language '{target_language}' "
                f"for command '{command_id}'"
            )

        source_word = languages[source_language]
        target_word = languages[target_language]
        translations[source_word] = target_word

    return translations


def validate_registry():
    data = load_commands()
    commands = data["commands"]
    errors = []

    languages = set(REQUIRED_LANGUAGES)

    for translations in commands.values():
        languages.update(translations.keys())

    for language_code in sorted(languages):
        missing = validate_language(language_code)

        if missing:
            errors.append(
                f"{language_code}: missing commands {missing}"
            )

        seen = {}
        for command_id, translations in commands.items():
            word = translations.get(language_code)

            if word is None:
                continue

            if word in seen:
                errors.append(
                    f"{language_code}: duplicate word '{word}' "
                    f"for '{seen[word]}' and '{command_id}'"
                )
            else:
                seen[word] = command_id

    return errors


if __name__ == "__main__":
    data = load_commands()

    print("LM CORE REGISTRY")
    print("Version:", data["version"])
    print("Commands:", len(data["commands"]))

    print("\nEnglish output:", get_command("output", "en"))
    print("Myanmar output:", get_command("output", "my"))

    for language in ("en", "my"):
        missing = validate_language(language)
        print(f"{language} missing commands:", missing)

    errors = validate_registry()

    print("\nRegistry validation:")
    if errors:
        for error in errors:
            print("[ERROR]", error)
    else:
        print("[PASS] Registry validation successful")

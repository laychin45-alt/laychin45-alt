import json
from pathlib import Path

CORE_DIR = Path(__file__).parent
COMMANDS_FILE = CORE_DIR / "commands.json"


def load_commands():
    with COMMANDS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data.get("commands"), dict):
        raise ValueError("Invalid TK Core command registry")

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


if __name__ == "__main__":
    data = load_commands()

    print("TK CORE REGISTRY")
    print("Version:", data["version"])
    print("Commands:", len(data["commands"]))

    print("\nEnglish output:", get_command("output", "en"))
    print("Myanmar output:", get_command("output", "my"))

    for language in ("en", "my"):
        missing = validate_language(language)
        print(f"{language} missing commands:", missing)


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

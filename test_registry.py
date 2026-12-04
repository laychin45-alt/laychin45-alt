import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import registry


class TestRegistryValidation(unittest.TestCase):

    def test_valid_registry(self):
        data = {
            "version": "1.0",
            "commands": {
                "output": {"en": "print", "my": "ပြပါ"}
            }
        }

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            path = Path(folder) / "commands.json"
            path.write_text(
                json.dumps(data, ensure_ascii=False),
                encoding="utf-8"
            )

            with patch.object(registry, "COMMANDS_FILE", path):
                self.assertEqual(
                    registry.load_commands()["version"], "1.0"
                )

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            path = Path(folder) / "commands.json"
            path.write_text("{invalid json", encoding="utf-8")

            with patch.object(registry, "COMMANDS_FILE", path):
                with self.assertRaises(ValueError):
                    registry.load_commands()

    def test_missing_version(self):
        data = {"commands": {"output": {"en": "print"}}}
        self.check_invalid_data(data)

    def test_empty_commands(self):
        data = {"version": "1.0", "commands": {}}
        self.check_invalid_data(data)

    def test_empty_translation(self):
        data = {
            "version": "1.0",
            "commands": {"output": {"en": ""}}
        }
        self.check_invalid_data(data)

    def test_duplicate_translation(self):
        data = {
            "version": "1.0",
            "commands": {
                "output": {"en": "print"},
                "display": {"en": "print"}
            }
        }

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            path = Path(folder) / "commands.json"
            path.write_text(
                json.dumps(data),
                encoding="utf-8"
            )

            with patch.object(registry, "COMMANDS_FILE", path):
                errors = registry.validate_registry()
                self.assertTrue(any("duplicate word" in e for e in errors))

    def test_missing_required_language(self):
        data = {
            "version": "1.0",
            "commands": {"output": {"en": "print"}}
        }
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            path = Path(folder) / "commands.json"
            path.write_text(
                json.dumps(data, ensure_ascii=False),
                encoding="utf-8"
            )
            with patch.object(registry, "COMMANDS_FILE", path):
                errors = registry.validate_registry()
                self.assertTrue(any("my: missing commands" in e for e in errors))

    def test_invalid_command_id(self):
        for command_id in ("File Write", "1output", "output!", "Output"):
            data = {
                "version": "1.0",
                "commands": {command_id: {"en": "test"}}
            }
            with self.subTest(command_id=command_id):
                self.check_invalid_data(data)

    def check_invalid_data(self, data):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            path = Path(folder) / "commands.json"
            path.write_text(
                json.dumps(data),
                encoding="utf-8"
            )

            with patch.object(registry, "COMMANDS_FILE", path):
                with self.assertRaises(ValueError):
                    registry.load_commands()


if __name__ == "__main__":
    unittest.main(verbosity=2)

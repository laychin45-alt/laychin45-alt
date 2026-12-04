import contextlib
import io
import unittest
from dataclasses import replace
from unittest.mock import patch

import tk
from core import resource_manager


class ResourceIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.old_variables = tk.variables.copy()
        self.old_functions = tk.functions.copy()
        self.old_language = tk.CURRENT_LANGUAGE

        tk.variables.clear()
        tk.functions.clear()
        tk.CURRENT_LANGUAGE = "en"

    def tearDown(self):
        tk.variables.clear()
        tk.variables.update(self.old_variables)

        tk.functions.clear()
        tk.functions.update(self.old_functions)

        tk.CURRENT_LANGUAGE = self.old_language

        self.assertIsNone(resource_manager.get_current_context())

    @contextlib.contextmanager
    def limits(self, **overrides):
        test_limits = replace(
            resource_manager.FREE_LIMITS,
            **overrides
        )
        with patch.dict(
            resource_manager._PROFILES,
            {"FREE": test_limits}
        ):
            yield

    def test_instruction_limit_enforced_by_interpreter(self):
        with self.limits(execution_instructions=2):
            with self.assertRaises(RuntimeError):
                tk.run("ပြပါ(1)\nပြပါ(2)\nပြပါ(3)")

        self.assertIsNone(resource_manager.get_current_context())

    def test_recursion_limit_enforced_by_interpreter(self):
        source = """လုပ်ဆောင်ချက် loop()
    loop()
ပြီးဆုံး
loop()"""

        with self.limits(function_recursion=2):
            with self.assertRaises(RuntimeError):
                tk.run(source)

        self.assertEqual(
            tk._function_recursion_depth, 0
        )

    def test_instruction_limit_cannot_be_caught(self):
        calls = 0

        def fail_on_second_instruction():
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("EXECUTION_LIMIT_EXCEEDED")

        source = """ကြိုးစားပါ
ပြပါ(1)
အမှားဖြစ်လျှင် အမှား
ပြပါ("CAUGHT")
ပြီးဆုံး"""

        output = io.StringIO()
        with patch.object(
            resource_manager,
            "consume_instructions",
            side_effect=fail_on_second_instruction,
        ):
            with contextlib.redirect_stdout(output):
                with self.assertRaises(tk.ResourceLimitError):
                    tk.run(source)

        self.assertNotIn("CAUGHT", output.getvalue())
        self.assertIsNone(resource_manager.get_current_context())

    def test_recursion_limit_cannot_be_caught(self):
        source = """လုပ်ဆောင်ချက် loop()
loop()
ပြီးဆုံး
ကြိုးစားပါ
loop()
အမှားဖြစ်လျှင် အမှား
ပြပါ("CAUGHT")
ပြီးဆုံး"""

        output = io.StringIO()
        with self.limits(function_recursion=2):
            with contextlib.redirect_stdout(output):
                with self.assertRaises(tk.ResourceLimitError):
                    tk.run(source)

        self.assertNotIn("CAUGHT", output.getvalue())
        self.assertEqual(tk._function_recursion_depth, 0)
        self.assertIsNone(resource_manager.get_current_context())

    def test_nested_runs_share_instruction_budget(self):
        source = """ထပ်လုပ် 3
    ပြပါ(1)
ပြီးဆုံး"""

        with self.limits(execution_instructions=5):
            with self.assertRaises(RuntimeError):
                tk.run(source)

    def test_separate_program_runs_get_fresh_budget(self):
        output = io.StringIO()

        with self.limits(execution_instructions=2):
            with contextlib.redirect_stdout(output):
                tk.run("ပြပါ(1)")
                tk.run("ပြပါ(2)")

        self.assertIn("၁", output.getvalue())
        self.assertIn("၂", output.getvalue())

    def test_context_is_cleaned_after_success(self):
        tk.run("ပြပါ(1)")
        self.assertIsNone(resource_manager.get_current_context())

    def test_context_is_cleaned_after_failure(self):
        with self.assertRaises(RuntimeError):
            with self.limits(execution_instructions=1):
                tk.run("ပြပါ(1)\nပြပါ(2)")

        self.assertIsNone(resource_manager.get_current_context())


if __name__ == "__main__":
    unittest.main(verbosity=2)

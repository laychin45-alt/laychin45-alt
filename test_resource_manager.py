import unittest
from dataclasses import FrozenInstanceError

from core.resource_manager import (
    ResourceLimits,
    FREE_LIMITS,
    get_current_context,
    get_current_limits,
    get_usage,
    resource_scope,
    consume_instructions,
    enter_function,
    leave_function,
    reserve_file_read,
)


class ResourceManagerTests(unittest.TestCase):

    def test_free_limits_match_existing_policy(self):
        self.assertEqual(FREE_LIMITS.execution_instructions, 100_000)
        self.assertEqual(FREE_LIMITS.function_recursion, 100)
        self.assertEqual(FREE_LIMITS.file_size_bytes, 20 * 1024 * 1024)
        self.assertEqual(FREE_LIMITS.file_read_budget_bytes, 50 * 1024 * 1024)
        self.assertEqual(FREE_LIMITS.list_items, 100_000)
        self.assertEqual(FREE_LIMITS.dict_items, 100_000)
        self.assertEqual(FREE_LIMITS.string_length, 1_000_000)
        self.assertEqual(FREE_LIMITS.logical_data_bytes, 10 * 1024 * 1024)

    def test_resource_limits_reject_invalid_values(self):
        values = FREE_LIMITS.__dict__.copy()
        for name in values:
            for invalid in (True, False, -1, 1.5, "10"):
                changed = values.copy()
                changed[name] = invalid
                with self.subTest(field=name, value=invalid):
                    with self.assertRaises(ValueError):
                        ResourceLimits(**changed)

    def test_instruction_amount_rejects_invalid_values(self):
        with resource_scope():
            for amount in (True, False, -1, 1.5, "1"):
                with self.subTest(amount=amount):
                    with self.assertRaises(ValueError):
                        consume_instructions(amount)
            self.assertEqual(get_usage().execution_instructions, 0)

    def test_file_read_size_rejects_invalid_values(self):
        with resource_scope():
            for size in (True, False, -1, 1.5, "1"):
                with self.subTest(size=size):
                    with self.assertRaises(ValueError):
                        reserve_file_read(size)
            self.assertEqual(get_usage().file_read_bytes, 0)

    def test_zero_instruction_limit_rejects_first_instruction(self):
        from dataclasses import replace
        from unittest.mock import patch
        from core import resource_manager

        limits = replace(FREE_LIMITS, execution_instructions=0)
        with patch.dict(resource_manager._PROFILES, {"FREE": limits}):
            with resource_scope():
                with self.assertRaisesRegex(RuntimeError, "EXECUTION_LIMIT_EXCEEDED"):
                    consume_instructions(1)
                self.assertEqual(get_usage().execution_instructions, 1)

    def test_zero_recursion_limit_rejects_function_entry(self):
        from dataclasses import replace
        from unittest.mock import patch
        from core import resource_manager

        limits = replace(FREE_LIMITS, function_recursion=0)
        with patch.dict(resource_manager._PROFILES, {"FREE": limits}):
            with resource_scope():
                with self.assertRaisesRegex(RuntimeError, "RECURSION_LIMIT_EXCEEDED"):
                    enter_function()
                self.assertEqual(get_usage().function_recursion_depth, 0)

    def test_zero_file_read_budget_allows_only_zero_bytes(self):
        from dataclasses import replace
        from unittest.mock import patch
        from core import resource_manager

        limits = replace(FREE_LIMITS, file_read_budget_bytes=0)
        with patch.dict(resource_manager._PROFILES, {"FREE": limits}):
            with resource_scope():
                self.assertEqual(reserve_file_read(0), 0)
                with self.assertRaisesRegex(MemoryError, "MEMORY_BUDGET_EXCEEDED"):
                    reserve_file_read(1)
                self.assertEqual(get_usage().file_read_bytes, 0)

    def test_zero_resource_limits_are_valid(self):
        values = {name: 0 for name in FREE_LIMITS.__dict__}
        limits = ResourceLimits(**values)
        self.assertTrue(all(value == 0 for value in limits.__dict__.values()))

    def test_instruction_limit_allows_exact_limit(self):
        with resource_scope():
            consume_instructions(FREE_LIMITS.execution_instructions)
            self.assertEqual(
                get_usage().execution_instructions,
                FREE_LIMITS.execution_instructions,
            )
            with self.assertRaisesRegex(RuntimeError, "EXECUTION_LIMIT_EXCEEDED"):
                consume_instructions(1)

    def test_recursion_limit_rejects_entry_at_exact_limit(self):
        with resource_scope():
            for _ in range(FREE_LIMITS.function_recursion):
                enter_function()

            self.assertEqual(
                get_usage().function_recursion_depth,
                FREE_LIMITS.function_recursion,
            )
            with self.assertRaisesRegex(RuntimeError, "RECURSION_LIMIT_EXCEEDED"):
                enter_function()

            for _ in range(FREE_LIMITS.function_recursion):
                leave_function()

    def test_file_read_budget_allows_exact_limit(self):
        with resource_scope():
            self.assertEqual(
                reserve_file_read(FREE_LIMITS.file_read_budget_bytes),
                FREE_LIMITS.file_read_budget_bytes,
            )
            self.assertEqual(reserve_file_read(0), FREE_LIMITS.file_read_budget_bytes)
            with self.assertRaisesRegex(MemoryError, "MEMORY_BUDGET_EXCEEDED"):
                reserve_file_read(1)

    def test_resource_context_is_reset_after_exception(self):
        self.assertIsNone(get_current_context())
        with self.assertRaisesRegex(RuntimeError, "test failure"):
            with resource_scope():
                raise RuntimeError("test failure")
        self.assertIsNone(get_current_context())

    def test_limits_are_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            FREE_LIMITS.list_items = 10

    def test_default_context_is_free(self):
        self.assertIsNone(get_current_context())
        with resource_scope() as context:
            self.assertEqual(context.profile, "FREE")
            self.assertIs(get_current_limits(), FREE_LIMITS)

    def test_nested_scope_shares_usage(self):
        with resource_scope():
            consume_instructions(10)
            with resource_scope() as nested:
                consume_instructions(5)
                self.assertEqual(nested.usage.execution_instructions, 15)
            self.assertEqual(get_usage().execution_instructions, 15)

    def test_separate_scopes_have_isolated_usage(self):
        with resource_scope():
            consume_instructions(7)
            self.assertEqual(get_usage().execution_instructions, 7)

        with resource_scope():
            self.assertEqual(get_usage().execution_instructions, 0)

    def test_file_read_budget_accounting(self):
        with resource_scope():
            self.assertEqual(reserve_file_read(100), 100)
            self.assertEqual(reserve_file_read(200), 300)
            self.assertEqual(get_usage().file_read_bytes, 300)

    def test_function_recursion_accounting(self):
        with resource_scope():
            enter_function()
            enter_function()
            self.assertEqual(get_usage().function_recursion_depth, 2)
            leave_function()
            leave_function()
            self.assertEqual(get_usage().function_recursion_depth, 0)

    def test_profile_cannot_change_inside_execution(self):
        with resource_scope():
            with self.assertRaises(RuntimeError):
                with resource_scope("PRO"):
                    pass

    def test_unknown_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            with resource_scope("UNKNOWN"):
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)

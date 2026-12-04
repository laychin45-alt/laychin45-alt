import subprocess
import sys
import unittest
from types import SimpleNamespace
import tk
from unittest.mock import patch
from pathlib import Path

from core.localization import set_current_language
from core.data_guard import (
    validate_value,
    validate_workspace,
    guarded_mutation,
    MAX_STRING_LENGTH,
    MAX_LIST_ITEMS,
    MAX_DICT_ITEMS,
)
from core.memory_guard import (
    reset_memory_budget, get_file_read_total, reserve_file_read,
)
from stdlib.file_library import FILE_FUNCTIONS
from stdlib import file_library


ROOT = Path(__file__).parent


class MemoryProtectionV2Tests(unittest.TestCase):

    def tearDown(self):
        set_current_language("my")
        tk.CURRENT_LANGUAGE = "my"

    def test_string_limit(self):
        with self.assertRaisesRegex(MemoryError, "String length limit exceeded"):
            set_current_language("en")
            validate_value("x" * (MAX_STRING_LENGTH + 1))

    def test_list_limit(self):
        with self.assertRaises(MemoryError):
            validate_value([0] * (MAX_LIST_ITEMS + 1))

    def test_dictionary_limit(self):
        with self.assertRaises(MemoryError):
            validate_value({i: i for i in range(MAX_DICT_ITEMS + 1)})

    def test_logical_data_budget(self):
        data = {str(i): "x" * 999_999 for i in range(11)}
        with self.assertRaisesRegex(MemoryError, "Logical data memory budget exceeded"):
            set_current_language("en")
            validate_workspace(data)

    def test_list_mutation_is_atomic(self):
        original = [0] * MAX_LIST_ITEMS
        variables = {"items": original}

        with self.assertRaises(MemoryError):
            guarded_mutation(
                variables, original,
                lambda data: data.append(1)
            )

        self.assertEqual(len(original), MAX_LIST_ITEMS)

    def test_dictionary_mutation_is_atomic(self):
        original = {i: i for i in range(MAX_DICT_ITEMS)}
        variables = {"items": original}

        with self.assertRaises(MemoryError):
            guarded_mutation(
                variables, original,
                lambda data: data.__setitem__("extra", 1)
            )

        self.assertEqual(len(original), MAX_DICT_ITEMS)

    def test_file_read_budget_accounting(self):
        test_file = ROOT / "_v2_automated_read_test.tmp"
        try:
            test_file.write_bytes(b"A" * 1024)
            reset_memory_budget()

            result = FILE_FUNCTIONS["read"](str(test_file))

            self.assertEqual(len(result), 1024)
            self.assertEqual(get_file_read_total(), 1024)
        finally:
            test_file.unlink(missing_ok=True)
            reset_memory_budget()

    def test_file_read_rejects_oversized_file_without_using_budget(self):
        test_file = ROOT / "_v2_read_size_limit_test.tmp"
        try:
            test_file.write_bytes(b"A" * 11)
            reset_memory_budget()
            with patch.object(file_library, "MAX_FILE_SIZE", 10):
                with self.assertRaises(ValueError):
                    FILE_FUNCTIONS["read"](str(test_file))
            self.assertEqual(get_file_read_total(), 0)
        finally:
            test_file.unlink(missing_ok=True)
            reset_memory_budget()

    def test_file_append_size_limit_preserves_original_content(self):
        test_file = ROOT / "_v2_append_size_limit_test.tmp"
        try:
            test_file.write_bytes(b"A" * 8)
            with patch.object(file_library, "MAX_FILE_SIZE", 10):
                with self.assertRaises(ValueError):
                    FILE_FUNCTIONS["append"](str(test_file), "BBB")
            self.assertEqual(test_file.read_bytes(), b"A" * 8)
        finally:
            test_file.unlink(missing_ok=True)

    def test_file_operations_reject_symlink(self):
        target_file = ROOT / "_v2_symlink_target.tmp"
        link_file = ROOT / "_v2_symlink_test.tmp"
        try:
            target_file.write_text("SAFE", encoding="utf-8")
            link_file.symlink_to(target_file)

            for operation in ("read", "write", "delete"):
                with self.subTest(operation=operation):
                    with self.assertRaises(PermissionError):
                        if operation == "read":
                            FILE_FUNCTIONS[operation](str(link_file))
                        elif operation == "write":
                            FILE_FUNCTIONS[operation](str(link_file), "CHANGED")
                        else:
                            FILE_FUNCTIONS[operation](str(link_file))

            self.assertEqual(target_file.read_text(encoding="utf-8"), "SAFE")
        finally:
            link_file.unlink(missing_ok=True)
            target_file.unlink(missing_ok=True)

    def test_invalid_file_read_sizes_are_rejected(self):
        reset_memory_budget()
        try:
            for size in (True, False, -1, 1.5, "1"):
                with self.subTest(size=size):
                    with self.assertRaises(ValueError):
                        reserve_file_read(size)
            self.assertEqual(get_file_read_total(), 0)
        finally:
            reset_memory_budget()

    def test_function_parameter_protection(self):
        test_file = ROOT / "_v2_automated_function_test.tk"
        source = '''လုပ်ဆောင်ချက် စမ်းသပ်(p1,p2,p3,p4,p5,p6,p7,p8,p9,p10,p11)
    ပြပါ("FUNCTION_BODY_EXECUTED")
ပြီးဆုံး

စမ်းသပ်("x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999,"x"*999999)
'''
        try:
            test_file.write_text(source, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "tk.py"), str(test_file)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )

            self.assertIn("စုစုပေါင်း Data အသုံးပြုမှု ကန့်သတ်ချက်", result.stdout)
            self.assertNotIn("FUNCTION_BODY_EXECUTED", result.stdout)
        finally:
            test_file.unlink(missing_ok=True)



    def test_nested_list_shared_reference_preserved(self):
        child = [1]
        parent = [child]
        variables = {"parent": parent, "child": child}

        guarded_mutation(
            variables, parent,
            lambda data: data[0].append(2)
        )

        self.assertEqual(child, [1, 2])
        self.assertIs(parent[0], child)

    def test_dictionary_shared_reference_preserved(self):
        shared = {"items": [10]}
        variables = {"a": shared, "b": shared}

        guarded_mutation(
            variables, shared,
            lambda data: data["items"].append(20)
        )

        self.assertEqual(shared["items"], [10, 20])
        self.assertIs(variables["a"], variables["b"])

    def test_removed_nested_child_keeps_mutation(self):
        child = [5]
        parent = [child]
        variables = {"parent": parent, "child": child}

        def change_and_remove(data):
            data[0].append(6)
            data.clear()

        guarded_mutation(variables, parent, change_and_remove)

        self.assertEqual(child, [5, 6])
        self.assertEqual(parent, [])


    def test_file_write_size_limit(self):
        from stdlib import file_library

        test_file = ROOT / "_v2_file_size_test.tmp"
        try:
            with patch.object(file_library, "MAX_FILE_SIZE", 10):
                with self.assertRaises(ValueError):
                    FILE_FUNCTIONS["write"](str(test_file), "A" * 11)
            self.assertFalse(test_file.exists())
        finally:
            test_file.unlink(missing_ok=True)

    def test_aggregate_file_read_budget_limit(self):
        from core import memory_guard

        first_file = ROOT / "_v2_read_budget_first.tmp"
        second_file = ROOT / "_v2_read_budget_second.tmp"
        try:
            first_file.write_bytes(b"A" * 700)
            second_file.write_bytes(b"B" * 400)

            reset_memory_budget()
            with patch.object(memory_guard, "MAX_FILE_READ_BUDGET", 1024):
                self.assertEqual(len(FILE_FUNCTIONS["read"](str(first_file))), 700)
                with self.assertRaises(MemoryError):
                    FILE_FUNCTIONS["read"](str(second_file))

            self.assertEqual(get_file_read_total(), 700)
        finally:
            first_file.unlink(missing_ok=True)
            second_file.unlink(missing_ok=True)
            reset_memory_budget()


    def test_self_referencing_list_validation(self):
        items = []
        items.append(items)

        validate_value(items)
        self.assertIs(items[0], items)

    def test_self_referencing_dictionary_validation(self):
        data = {}
        data["self"] = data

        validate_value(data)
        size = validate_workspace({"data": data})

        self.assertGreater(size, 0)
        self.assertIs(data["self"], data)

    def test_cyclic_list_mutation_preserves_reference(self):
        cycle = []
        cycle.append(cycle)

        guarded_mutation(
            {"cycle": cycle},
            cycle,
            lambda candidate: candidate.append("OK"),
        )

        self.assertIs(cycle[0], cycle)
        self.assertEqual(cycle[1], "OK")

    def test_cyclic_dictionary_mutation_preserves_reference(self):
        cycle = {}
        cycle["self"] = cycle

        guarded_mutation(
            {"cycle": cycle},
            cycle,
            lambda candidate: candidate.update({"result": "OK"}),
        )

        self.assertIs(cycle["self"], cycle)
        self.assertEqual(cycle["result"], "OK")

    def test_failed_cyclic_mutation_is_atomic(self):
        cycle = []
        cycle.append(cycle)
        before = len(cycle)

        with self.assertRaises(MemoryError):
            guarded_mutation(
                {"cycle": cycle},
                cycle,
                lambda candidate: candidate.append(
                    "x" * (MAX_STRING_LENGTH + 1)
                ),
            )

        self.assertEqual(len(cycle), before)
        self.assertIs(cycle[0], cycle)


    def test_oversized_workspace_rejected_before_deepcopy(self):
        target = ["x" * 999_999 for _ in range(11)]
        variables = {"target": target}

        with patch("copy.deepcopy") as deepcopy:
            with self.assertRaises(MemoryError):
                guarded_mutation(
                    variables,
                    target,
                    lambda data: data.append("OK"),
                )

            deepcopy.assert_not_called()


    def test_source_loader_enforces_file_size_limit(self):
        test_file = ROOT / "_source_size_limit_test.tmp"
        test_file.write_bytes(b"x" * (1024 * 1024 + 1))

        try:
            set_current_language("en")
            tk.CURRENT_LANGUAGE = "en"
            limits = SimpleNamespace(file_size_bytes=1024 * 1024)

            with patch.object(
                tk.resource_manager,
                "get_current_limits",
                return_value=limits,
            ):
                with self.assertRaises(tk.SourceFileSizeError) as caught:
                    tk._load_source_file(test_file)

            self.assertEqual(
                tk.error_message(caught.exception),
                "File exceeds the 1 MB size limit.",
            )
        finally:
            test_file.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)

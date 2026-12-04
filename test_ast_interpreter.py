import unittest
from dataclasses import replace
from unittest.mock import patch
from core import resource_manager

from core.ast_interpreter import ASTInterpreter


class TestASTInterpreter(unittest.TestCase):
    def run_source(self, source):
        output = []
        vm = ASTInterpreter(output=output.append)
        vm.execute(source)
        return vm, output

    def test_variable_and_output(self):
        vm, output = self.run_source(
            "သတ်မှတ် x = ၂\nပြပါ(x)"
        )
        self.assertEqual(vm.variables["x"], 2)
        self.assertEqual(output, ["၂"])

    def test_if_else_and_repeat(self):
        vm, output = self.run_source(
            "သတ်မှတ် x = ၀\n"
            "ထပ်လုပ် ၃\n"
            "သတ်မှတ် x = x + ၁\n"
            "ပြီးဆုံး\n"
            "အကယ်၍ x == ၃\n"
            "ပြပါ(\"အောင်မြင်\")\n"
            "မဟုတ်လျှင်\n"
            "ပြပါ(\"မအောင်မြင်\")\n"
            "ပြီးဆုံး"
        )
        self.assertEqual(vm.variables["x"], 3)
        self.assertEqual(output, ["အောင်မြင်"])

    def test_function_return(self):
        vm, output = self.run_source(
            "လုပ်ဆောင်ချက် ပေါင်းတွက်(a, b)\n"
            "ပြန်ပေး(a + b)\n"
            "ပြီးဆုံး\n"
            "သတ်မှတ် result = ပေါင်းတွက်(၁၀, ၂၀)\n"
            "ပြပါ(result)"
        )
        self.assertEqual(vm.variables["result"], 30)
        self.assertEqual(output, ["၃၀"])
        self.assertEqual(vm.function_depth, 0)

    def test_function_local_scope(self):
        vm, _ = self.run_source(
            "လုပ်ဆောင်ချက် စမ်းသပ်(a)\n"
            "သတ်မှတ် local = a + ၁\n"
            "ပြန်ပေး(local)\n"
            "ပြီးဆုံး\n"
            "သတ်မှတ် result = စမ်းသပ်(၅)"
        )
        self.assertEqual(vm.variables["result"], 6)
        self.assertNotIn("local", vm.variables)
        self.assertEqual(vm.function_depth, 0)

    def test_recursion_limit_cannot_be_caught(self):
        output = []
        vm = ASTInterpreter(output=output.append)
        source = (
            "လုပ်ဆောင်ချက် ထပ်ခေါ်()\n"
            "ထပ်ခေါ်()\n"
            "ပြီးဆုံး\n"
            "ကြိုးစားပါ\n"
            "ထပ်ခေါ်()\n"
            "အမှားဖြစ်လျှင် အမှား\n"
            'ပြပါ("ဖမ်းမိ")\n'
            "ပြီးဆုံး"
        )
        limited = replace(
            resource_manager.FREE_LIMITS,
            function_recursion=1,
        )
        with patch.dict(resource_manager._PROFILES, {"FREE": limited}):
            with self.assertRaisesRegex(
                RuntimeError, "^RECURSION_LIMIT_EXCEEDED$"
            ):
                vm.execute(source)

        self.assertEqual(output, [])
        self.assertEqual(vm.function_depth, 0)

    def test_try_catch(self):
        vm, output = self.run_source(
            "ကြိုးစားပါ\n"
            "သတ်မှတ် x = ၁ / ၀\n"
            "အမှားဖြစ်လျှင် အမှား\n"
            "ပြပါ(\"ဖမ်းမိ\")\n"
            "ပြီးဆုံး\n"
            "ပြပါ(\"ဆက်လုပ်မည်\")"
        )
        self.assertEqual(output, ["ဖမ်းမိ", "ဆက်လုပ်မည်"])
        self.assertNotIn("x", vm.variables)

    def test_typed_catch(self):
        _, output = self.run_source(
            "ကြိုးစားပါ\n"
            "သတ်မှတ် x = ၁ / ၀\n"
            "အမှားဖြစ်လျှင် သုညစားအမှား အမှား\n"
            "ပြပါ(\"ဖမ်းမိ\")\n"
            "ပြီးဆုံး"
        )
        self.assertEqual(output, ["ဖမ်းမိ"])

    def test_return_outside_function_is_rejected(self):
        vm = ASTInterpreter(output=lambda value: None)
        source = (
            "ကြိုးစားပါ\n"
            "ပြန်ပေး(၁၀)\n"
            "အမှားဖြစ်လျှင် အမှား\n"
            "ပြပါ(\"ဖမ်းမိ\")\n"
            "ပြီးဆုံး"
        )
        with self.assertRaisesRegex(SyntaxError, "Return outside function"):
            vm.execute(source)

    def test_function_depth_restored_after_error(self):
        vm = ASTInterpreter(output=lambda value: None)
        source = (
            "လုပ်ဆောင်ချက် ပျက်ကွက်()\n"
            "သတ်မှတ် x = ၁ / ၀\n"
            "ပြီးဆုံး\n"
            "ပျက်ကွက်()"
        )
        with self.assertRaises(ZeroDivisionError):
            vm.execute(source)
        self.assertEqual(vm.function_depth, 0)



    def test_math_namespace_functions(self):
        vm, _ = self.run_source(
            "သတ်မှတ် root = math.sqrt(၂၅)\n"
            "သတ်မှတ် power = math.pow(၂, ၃)"
        )
        self.assertAlmostEqual(vm.variables["root"], 5)
        self.assertAlmostEqual(vm.variables["power"], 8)

    def test_string_namespace_functions(self):
        vm, _ = self.run_source(
            'သတ်မှတ် result = string.upper("lm")'
        )
        self.assertEqual(vm.variables["result"], "LM")

    def test_unknown_math_function_is_rejected(self):
        vm = ASTInterpreter(output=lambda value: None)
        with self.assertRaises(ValueError):
            vm.execute("သတ်မှတ် x = math.unknown(၁)")

    def test_unknown_namespace_is_rejected(self):
        vm = ASTInterpreter(output=lambda value: None)
        with self.assertRaises(ValueError):
            vm.execute('သတ်မှတ် x = unknown.run("test")')

if __name__ == "__main__":
    unittest.main()

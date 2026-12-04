import unittest

from core.parser import parse


class TestParser(unittest.TestCase):

    def test_myanmar_variable_and_output(self):
        tree = parse(
            'သတ်မှတ် အသက် = ၂၀\nပြပါ(အသက် + ၅)',
            "my"
        )
        self.assertEqual(len(tree.children), 2)
        self.assertEqual(
            tree.children[0].kind,
            "VariableDeclaration"
        )
        self.assertEqual(tree.children[0].value, "အသက်")
        self.assertEqual(tree.children[1].kind, "Output")

    def test_english_variable_and_output(self):
        tree = parse(
            'let age = 20\nprint(age + 5)',
            "en"
        )
        self.assertEqual(len(tree.children), 2)
        self.assertEqual(tree.children[0].value, "age")
        self.assertEqual(tree.children[1].kind, "Output")

    def test_function_call(self):
        tree = parse(
            'ပြပါ(ပေါင်း(၁၀, ၂၀))',
            "my"
        )
        call = tree.children[0].children[0]
        self.assertEqual(call.kind, "FunctionCall")
        self.assertEqual(call.value, "ပေါင်း")
        self.assertEqual(len(call.children), 2)

    def test_operator_precedence(self):
        tree = parse('ပြပါ(၁ + ၂ * ၃)', "my")
        expression = tree.children[0].children[0]

        self.assertEqual(expression.value, "+")
        self.assertEqual(expression.children[1].value, "*")

    def test_comparison(self):
        tree = parse('ပြပါ(၁၀ >= ၅)', "my")
        expression = tree.children[0].children[0]

        self.assertEqual(expression.kind, "BinaryExpression")
        self.assertEqual(expression.value, ">=")

    def test_boolean_and_not(self):
        tree = parse(
            'ပြပါ(မှန် နှင့် မှား)\nပြပါ(မဟုတ် မှား)',
            "my"
        )
        first = tree.children[0].children[0]
        second = tree.children[1].children[0]

        self.assertEqual(first.value, "and")
        self.assertEqual(second.kind, "UnaryExpression")
        self.assertEqual(second.value, "not")

    def test_string_literal(self):
        tree = parse('ပြပါ("မင်္ဂလာပါ")', "my")
        expression = tree.children[0].children[0]

        self.assertEqual(expression.kind, "String")
        self.assertEqual(expression.value, "မင်္ဂလာပါ")

    def test_invalid_variable_syntax(self):
        with self.assertRaises(SyntaxError):
            parse('သတ်မှတ် အသက် ၂၀', "my")


    def test_english_if_else(self):
        tree = parse(
            'if age >= 18\n'
            '    print("ADULT")\n'
            'else\n'
            '    print("MINOR")\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "If")
        self.assertEqual(len(node.children[1].children), 1)
        self.assertEqual(len(node.children[2].children), 1)

    def test_myanmar_if_else(self):
        tree = parse(
            'အကယ်၍ အသက် >= ၁၈\n'
            '    ပြပါ("ADULT")\n'
            'မဟုတ်လျှင်\n'
            '    ပြပါ("MINOR")\n'
            'ပြီးဆုံး',
            "my",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "If")
        self.assertEqual(len(node.children[1].children), 1)
        self.assertEqual(len(node.children[2].children), 1)

    def test_if_without_else(self):
        tree = parse(
            'if age >= 18\n'
            '    print("ADULT")\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "If")
        self.assertEqual(len(node.children[1].children), 1)
        self.assertEqual(len(node.children[2].children), 0)

    def test_nested_if_else(self):
        code = (
            'if age >= 18\n'
            '    if age >= 21\n'
            '        print("ADULT")\n'
            '    else\n'
            '        print("YOUNG ADULT")\n'
            '    end\n'
            'else\n'
            '    print("MINOR")\n'
            'end'
        )
        tree = parse(code, "en")
        outer = tree.children[0]
        inner = outer.children[1].children[0]

        self.assertEqual(outer.kind, "If")
        self.assertEqual(inner.kind, "If")
        self.assertEqual(len(inner.children[1].children), 1)
        self.assertEqual(len(inner.children[2].children), 1)
        self.assertEqual(len(outer.children[2].children), 1)

    def test_missing_end(self):
        code = 'if age >= 18\n    print("ADULT")'
        with self.assertRaises(SyntaxError):
            parse(code, "en")

    def test_unexpected_block_keyword(self):
        for code in ("else\n", "end\n"):
            with self.subTest(code=code):
                with self.assertRaises(SyntaxError):
                    parse(code, "en")



    def test_myanmar_repeat_loop(self):
        tree = parse(
            'ထပ်လုပ် ၅\n'
            '    ပြပါ("မင်္ဂလာပါ")\n'
            'ပြီးဆုံး',
            "my",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Repeat")
        self.assertEqual(node.children[0].value, 5)
        self.assertEqual(len(node.children[1].children), 1)

    def test_english_repeat_loop(self):
        tree = parse(
            'repeat 3\n'
            '    print("HELLO")\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Repeat")
        self.assertEqual(node.children[0].value, 3)
        self.assertEqual(len(node.children[1].children), 1)

    def test_nested_repeat_loops(self):
        code = (
            'repeat 2\n'
            '    print("OUTER")\n'
            '    repeat 3\n'
            '        print("INNER")\n'
            '    end\n'
            'end'
        )
        tree = parse(code, "en")
        outer = tree.children[0]
        inner = outer.children[1].children[1]
        self.assertEqual(outer.kind, "Repeat")
        self.assertEqual(inner.kind, "Repeat")
        self.assertEqual(inner.children[0].value, 3)

    def test_if_inside_repeat_loop(self):
        code = (
            'repeat 2\n'
            '    if age > 18\n'
            '        print("ADULT")\n'
            '    end\n'
            'end'
        )
        tree = parse(code, "en")
        loop = tree.children[0]
        condition = loop.children[1].children[0]
        self.assertEqual(loop.kind, "Repeat")
        self.assertEqual(condition.kind, "If")

    def test_repeat_loop_without_end(self):
        code = 'repeat 2\n    print("HELLO")'
        with self.assertRaises(SyntaxError):
            parse(code, "en")

    def test_repeat_loop_rejects_negative_count(self):
        code = 'repeat -1\n    print("HELLO")\nend'
        with self.assertRaises(SyntaxError):
            parse(code, "en")


class TestParserFunction(unittest.TestCase):

    def test_english_function_with_parameters(self):
        tree = parse(
            'function greet(name)\n'
            '    print(name)\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Function")
        self.assertEqual(node.value, "greet")
        self.assertEqual(node.children[0].children[0].value, "name")
        self.assertEqual(node.children[1].children[0].kind, "Output")

    def test_myanmar_function_with_parameters(self):
        tree = parse(
            'လုပ်ဆောင်ချက် ပေါင်းတွက်(က, ခ)\n'
            '    ပြန်ပေး(က + ခ)\n'
            'ပြီးဆုံး',
            "my",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Function")
        self.assertEqual(node.value, "ပေါင်းတွက်")
        self.assertEqual(len(node.children[0].children), 2)
        self.assertEqual(node.children[1].children[0].kind, "Return")

    def test_function_without_parameters(self):
        tree = parse(
            'function greet\n'
            '    print("HELLO")\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Function")
        self.assertEqual(node.value, "greet")
        self.assertEqual(len(node.children[0].children), 0)

    def test_function_with_if_and_loop(self):
        code = (
            'function check(age)\n'
            '    if age > 18\n'
            '        repeat 2\n'
            '            print("ADULT")\n'
            '        end\n'
            '    end\n'
            '    return(age)\n'
            'end'
        )
        tree = parse(code, "en")
        function = tree.children[0]
        body = function.children[1]
        self.assertEqual(body.children[0].kind, "If")
        self.assertEqual(body.children[1].kind, "Return")
        loop = body.children[0].children[1].children[0]
        self.assertEqual(loop.kind, "Repeat")

    def test_function_without_end(self):
        code = 'function greet(name)\n    print(name)'
        with self.assertRaises(SyntaxError):
            parse(code, "en")

    def test_unexpected_function_keyword(self):
        with self.assertRaises(SyntaxError):
            parse('function\n', "en")



class TestParserTryCatch(unittest.TestCase):
    def test_english_try_catch(self):
        tree = parse(
            'try\n'
            '    let result = 10 / 0\n'
            'catch\n'
            '    print("ERROR")\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Try")
        self.assertEqual(len(node.children), 2)
        self.assertEqual(node.value, (None, None))
        self.assertEqual(node.children[0].children[0].kind, "VariableDeclaration")
        self.assertEqual(node.children[1].children[0].kind, "Output")

    def test_english_typed_catch(self):
        tree = parse(
            'try\n'
            '    print(+1)\n'
            'catch ValueError error\n'
            '    print(error)\n'
            'end',
            "en",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Try")
        self.assertEqual(node.value, ("ValueError", "error"))

    def test_myanmar_typed_catch(self):
        tree = parse(
            'ကြိုးစားပါ\n'
            '    သတ်မှတ် ရလဒ် = ၁၀ / ၀\n'
            'အမှားဖြစ်လျှင် သုညစားအမှား အမှား\n'
            '    ပြပါ(အမှား)\n'
            'ပြီးဆုံး',
            "my",
        )
        node = tree.children[0]
        self.assertEqual(node.kind, "Try")
        self.assertEqual(node.value, ("သုညစားအမှား", "အမှား"))
        self.assertEqual(node.children[1].children[0].kind, "Output")

    def test_catch_with_error_variable_only(self):
        tree = parse(
            'try\n'
            '    print(+1)\n'
            'catch error\n'
            '    print(error)\n'
            'end',
            "en",
        )
        self.assertEqual(tree.children[0].value, (None, "error"))

    def test_nested_try_catch(self):
        tree = parse(
            'try\n'
            '    try\n'
            '        print(+1)\n'
            '    catch inner_error\n'
            '        print(inner_error)\n'
            '    end\n'
            'catch outer_error\n'
            '    print(outer_error)\n'
            'end',
            "en",
        )
        outer = tree.children[0]
        inner = outer.children[0].children[0]
        self.assertEqual(outer.kind, "Try")
        self.assertEqual(inner.kind, "Try")
        self.assertEqual(inner.value, (None, "inner_error"))
        self.assertEqual(outer.value, (None, "outer_error"))

    def test_try_without_end(self):
        with self.assertRaises(SyntaxError):
            parse('try\n    print("HELLO")\ncatch\n    print("ERROR")', "en")


if __name__ == "__main__":
    unittest.main()

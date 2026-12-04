import unittest
from core.lexer import lex


class LexerTests(unittest.TestCase):

    def test_multilingual_keywords(self):
        keywords = {
            "ပြပါ": "output",
            "print": "output",
            "显示": "output",
            "表示": "output",
            "출력": "output",
        }
        for word in keywords:
            with self.subTest(word=word):
                tokens = lex(word, keywords)
                self.assertEqual(tokens[0].kind, "KEYWORD")
                self.assertEqual(tokens[0].value, "output")

    def test_myanmar_keywords_with_punctuation(self):
        keywords = {
            "အကယ်၍": "condition",
            "မဟုတ်လျှင်": "alternative",
        }

        for word, expected in keywords.items():
            with self.subTest(word=word):
                tokens = lex(word, keywords)
                self.assertEqual(tokens[0].kind, "KEYWORD")
                self.assertEqual(tokens[0].value, expected)

    def test_unicode_identifier(self):
        tokens = lex("အမည်")
        self.assertEqual(tokens[0].kind, "IDENTIFIER")
        self.assertEqual(tokens[0].value, "အမည်")

    def test_multilingual_unicode_identifiers(self):
        words = [
            "မြန်မာဘာသာ",
            "العربية",
            "नमस्ते",
            "こんにちは",
            "中文变量",
            "한국어",
        ]
        for word in words:
            with self.subTest(word=word):
                tokens = lex(word)
                self.assertEqual(tokens[0].kind, "IDENTIFIER")
                self.assertEqual(tokens[0].value, word)

    def test_unicode_nfc_normalization(self):
        composed = lex("é")[0]
        decomposed = lex("e" + chr(0x0301))[0]

        self.assertEqual(composed.kind, "IDENTIFIER")
        self.assertEqual(decomposed.kind, "IDENTIFIER")
        self.assertEqual(composed.value, decomposed.value)
        self.assertEqual(decomposed.value, "é")

    def test_myanmar_numbers(self):
        tokens = lex("၁၂၃")
        self.assertEqual(tokens[0].kind, "NUMBER")
        self.assertEqual(tokens[0].value, "123")

    def test_string_and_comment(self):
        tokens = lex('print("hello") # comment')
        values = [t.value for t in tokens]
        self.assertIn('"hello"', values)
        self.assertNotIn("comment", values)

    def test_line_positions(self):
        tokens = lex("print\nname")
        self.assertEqual(tokens[0].line, 1)
        self.assertEqual(tokens[2].line, 2)

    def test_dot_punctuation(self):
        tokens = lex("math.sqrt(25)")
        actual = [(t.kind, t.value) for t in tokens]
        expected = [
            ("IDENTIFIER", "math"),
            ("PUNCTUATION", "."),
            ("IDENTIFIER", "sqrt"),
            ("PUNCTUATION", "("),
            ("NUMBER", "25"),
            ("PUNCTUATION", ")"),
            ("EOF", ""),
        ]
        self.assertEqual(actual, expected)

    def test_invalid_character(self):
        with self.assertRaises(SyntaxError):
            lex("print @")

    def test_invalid_source_type(self):
        with self.assertRaises(TypeError):
            lex(123)


if __name__ == "__main__":
    unittest.main(verbosity=2)

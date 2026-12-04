import ast
from dataclasses import dataclass

from core.lexer import lex
from core.registry import load_commands


@dataclass(frozen=True)
class ASTNode:
    kind: str
    value: object = None
    children: tuple = ()
    line: int = 1
    column: int = 1


class Parser:
    PRECEDENCE = {
        "or": 10,
        "and": 20,
        "==": 30,
        "!=": 30,
        ">": 30,
        "<": 30,
        ">=": 30,
        "<=": 30,
        "+": 40,
        "-": 40,
        "*": 50,
        "/": 50,
        "%": 50,
    }

    def __init__(self, source, language="my"):
        registry = load_commands()
        self.keywords = {}

        for command_id, translations in registry["commands"].items():
            if language not in translations:
                raise ValueError(
                    f"Unsupported language: {language}"
                )
            self.keywords[translations[language]] = command_id

        self.tokens = lex(source, self.keywords)
        self.position = 0

    def current(self):
        return self.tokens[self.position]

    def advance(self):
        token = self.current()
        if token.kind != "EOF":
            self.position += 1
        return token

    def error(self, message):
        token = self.current()
        raise SyntaxError(
            f"{message} at line {token.line}, "
            f"column {token.column}"
        )

    def expect(self, kind, value=None):
        token = self.current()

        if token.kind != kind:
            self.error(f"Expected {kind}")

        if value is not None and token.value != value:
            self.error(f"Expected {value!r}")

        return self.advance()

    def skip_newlines(self):
        while self.current().kind == "NEWLINE":
            self.advance()

    def parse(self):
        statements = []
        self.skip_newlines()

        while self.current().kind != "EOF":
            statements.append(self.parse_statement())
            self.skip_newlines()

        token = self.current()
        return ASTNode(
            "Program",
            children=tuple(statements),
            line=token.line,
            column=token.column,
        )

    def parse_statement(self):
        token = self.current()

        if token.kind == "KEYWORD":
            if token.value == "variable":
                return self.parse_variable()
            if token.value == "condition":
                return self.parse_if()
            if token.value == "loop":
                return self.parse_repeat()
            if token.value == "function":
                return self.parse_function()
            if token.value == "try":
                return self.parse_try()
            if token.value in ("alternative", "catch", "end"):
                self.error("Unexpected block keyword")
            if token.value == "output":
                return self.parse_call_statement("Output")
            if token.value == "return":
                return self.parse_call_statement("Return")

        expression = self.parse_expression()
        return ASTNode(
            "ExpressionStatement",
            children=(expression,),
            line=token.line,
            column=token.column,
        )

    def parse_block(self, stop_keywords):
        statements = []
        self.skip_newlines()

        while self.current().kind != "EOF":
            token = self.current()
            if token.kind == "KEYWORD" and token.value in stop_keywords:
                break

            statements.append(self.parse_statement())
            self.skip_newlines()

        token = self.current()
        return ASTNode(
            "Block",
            children=tuple(statements),
            line=token.line,
            column=token.column,
        )

    def parse_try(self):
        start = self.advance()
        self.expect("NEWLINE")

        try_block = self.parse_block({"catch", "end"})
        self.expect("KEYWORD", "catch")

        catch_header = []
        while self.current().kind != "NEWLINE":
            catch_header.append(self.expect("IDENTIFIER"))

        self.expect("NEWLINE")

        if len(catch_header) > 2:
            self.error("Catch accepts at most an error type and variable")

        error_type = None
        error_variable = None

        if len(catch_header) == 1:
            error_variable = catch_header[0].value
        elif len(catch_header) == 2:
            error_type = catch_header[0].value
            error_variable = catch_header[1].value

        catch_block = self.parse_block({"end"})
        self.expect("KEYWORD", "end")

        return ASTNode(
            "Try",
            value=(error_type, error_variable),
            children=(try_block, catch_block),
            line=start.line,
            column=start.column,
        )

    def parse_if(self):
        start = self.advance()
        condition = self.parse_expression()
        self.expect("NEWLINE")

        then_block = self.parse_block({"alternative", "end"})
        else_block = ASTNode("Block")

        if (
            self.current().kind == "KEYWORD"
            and self.current().value == "alternative"
        ):
            self.advance()
            self.expect("NEWLINE")
            else_block = self.parse_block({"end"})

        self.expect("KEYWORD", "end")

        return ASTNode(
            "If",
            children=(condition, then_block, else_block),
            line=start.line,
            column=start.column,
        )

    def parse_repeat(self):
        start = self.advance()
        count = self.parse_expression()

        if (
            count.kind != "Number"
            or not isinstance(count.value, int)
            or isinstance(count.value, bool)
            or count.value < 0
        ):
            self.error("Loop count must be a non-negative integer")

        self.expect("NEWLINE")
        body = self.parse_block({"end"})
        self.expect("KEYWORD", "end")

        return ASTNode(
            "Repeat",
            children=(count, body),
            line=start.line,
            column=start.column,
        )

    def parse_function(self):
        start = self.advance()
        name = self.expect("IDENTIFIER")
        parameters = []

        if self.current().kind == "PUNCTUATION" and self.current().value == "(":
            self.advance()

            if not (
                self.current().kind == "PUNCTUATION"
                and self.current().value == ")"
            ):
                parameters.append(self.expect("IDENTIFIER"))
                while (
                    self.current().kind == "PUNCTUATION"
                    and self.current().value == ","
                ):
                    self.advance()
                    parameters.append(self.expect("IDENTIFIER"))

            self.expect("PUNCTUATION", ")")

        self.expect("NEWLINE")
        body = self.parse_block({"end"})
        self.expect("KEYWORD", "end")

        parameter_nodes = tuple(
            ASTNode(
                "Parameter",
                value=parameter.value,
                line=parameter.line,
                column=parameter.column,
            )
            for parameter in parameters
        )

        parameter_block = ASTNode(
            "Parameters",
            children=parameter_nodes,
            line=start.line,
            column=start.column,
        )

        return ASTNode(
            "Function",
            value=name.value,
            children=(parameter_block, body),
            line=start.line,
            column=start.column,
        )

    def parse_variable(self):
        start = self.advance()
        name = self.expect("IDENTIFIER")
        self.expect("OPERATOR", "=")
        value = self.parse_expression()

        return ASTNode(
            "VariableDeclaration",
            value=name.value,
            children=(value,),
            line=start.line,
            column=start.column,
        )

    def parse_call_statement(self, kind):
        start = self.advance()
        self.expect("PUNCTUATION", "(")
        value = self.parse_expression()
        self.expect("PUNCTUATION", ")")

        return ASTNode(
            kind,
            children=(value,),
            line=start.line,
            column=start.column,
        )

    def parse_expression(self, min_precedence=0):
        left = self.parse_prefix()

        while True:
            token = self.current()

            if token.kind == "PUNCTUATION" and token.value == ".":
                if left.kind != "Identifier" or "." in str(left.value):
                    self.error("Invalid namespace reference")

                self.advance()
                member = self.current()

                if member.kind != "IDENTIFIER":
                    self.error("Expected function name after namespace")

                self.advance()
                left = ASTNode(
                    "Identifier",
                    value=f"{left.value}.{member.value}",
                    line=left.line,
                    column=left.column,
                )
                continue

            if token.kind == "PUNCTUATION" and token.value == "(":
                if 80 < min_precedence:
                    break
                left = self.parse_function_call(left)
                continue

            operator = token.value

            if token.kind == "KEYWORD":
                if operator not in ("and", "or"):
                    break
            elif token.kind != "OPERATOR":
                break

            precedence = self.PRECEDENCE.get(operator)
            if precedence is None or precedence < min_precedence:
                break

            self.advance()
            right = self.parse_expression(precedence + 1)

            left = ASTNode(
                "BinaryExpression",
                value=operator,
                children=(left, right),
                line=token.line,
                column=token.column,
            )

        return left

    def parse_prefix(self):
        token = self.advance()

        if token.kind == "NUMBER":
            value = (
                float(token.value)
                if "." in token.value
                else int(token.value)
            )
            return ASTNode(
                "Number",
                value=value,
                line=token.line,
                column=token.column,
            )

        if token.kind == "STRING":
            try:
                value = ast.literal_eval(token.value)
            except (ValueError, SyntaxError):
                self.error("Invalid string literal")

            return ASTNode(
                "String",
                value=value,
                line=token.line,
                column=token.column,
            )

        if token.kind == "IDENTIFIER":
            return ASTNode(
                "Identifier",
                value=token.value,
                line=token.line,
                column=token.column,
            )

        if token.kind == "KEYWORD":
            if token.value in ("true", "false"):
                return ASTNode(
                    "Boolean",
                    value=(token.value == "true"),
                    line=token.line,
                    column=token.column,
                )

            if token.value == "not":
                operand = self.parse_expression(60)
                return ASTNode(
                    "UnaryExpression",
                    value="not",
                    children=(operand,),
                    line=token.line,
                    column=token.column,
                )

            self.error("Unexpected keyword")

        if token.kind == "OPERATOR" and token.value in ("-", "+"):
            operand = self.parse_expression(60)
            return ASTNode(
                "UnaryExpression",
                value=token.value,
                children=(operand,),
                line=token.line,
                column=token.column,
            )

        if token.kind == "PUNCTUATION" and token.value == "(":
            expression = self.parse_expression()
            self.expect("PUNCTUATION", ")")
            return expression

        self.error("Unexpected token")

    def parse_function_call(self, function):
        self.expect("PUNCTUATION", "(")
        arguments = []

        if not (
            self.current().kind == "PUNCTUATION"
            and self.current().value == ")"
        ):
            while True:
                arguments.append(self.parse_expression())

                if (
                    self.current().kind == "PUNCTUATION"
                    and self.current().value == ","
                ):
                    self.advance()
                    continue
                break

        self.expect("PUNCTUATION", ")")

        return ASTNode(
            "FunctionCall",
            value=function.value,
            children=tuple(arguments),
            line=function.line,
            column=function.column,
        )


def parse(source, language="my"):
    return Parser(source, language).parse()

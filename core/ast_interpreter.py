"""Standalone AST interpreter for LM LANGUAGE."""

from core.parser import parse as parse_source
from core import resource_manager
from core.data_guard import validate_workspace
from stdlib.math_library import MATH_FUNCTIONS
from stdlib.string_library import STRING_FUNCTIONS


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class ASTInterpreter:
    def __init__(self, language="my", output=None):
        self.language = language
        self.output = output or print
        self.variables = {}
        self.functions = {}
        self.scopes = [self.variables]
        self.function_depth = 0

    def _tick(self):
        resource_manager.consume_instructions()

    def _visible_variables(self):
        visible = {}
        for scope in self.scopes:
            visible.update(scope)
        return visible

    def _lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise NameError(f"Unknown variable: {name}")

    def _assign(self, name, value):
        visible = self._visible_variables()
        validate_workspace(visible, name=name, value=value)
        self.scopes[-1][name] = value

    def execute(self, source):
        program = parse_source(source, self.language)

        with resource_manager.resource_scope():
            self.execute_block(program)

        return self.variables

    def execute_block(self, block):
        for statement in block.children:
            self._tick()
            self.execute_statement(statement)

    def execute_statement(self, node):
        kind = node.kind

        if kind == "VariableDeclaration":
            value = self.evaluate(node.children[0])
            self._assign(node.value, value)
            return

        if kind == "Output":
            value = self.evaluate(node.children[0])
            if self.language == "my" and isinstance(value, int):
                value = str(value).translate(
                    str.maketrans("0123456789", "၀၁၂၃၄၅၆၇၈၉")
                )
            self.output(value)
            return

        if kind == "Return":
            if self.function_depth == 0:
                raise SyntaxError("Return outside function")
            raise ReturnSignal(self.evaluate(node.children[0]))

        if kind == "ExpressionStatement":
            self.evaluate(node.children[0])
            return

        if kind == "If":
            condition, then_block, else_block = node.children
            if self.evaluate(condition):
                self.execute_block(then_block)
            else:
                self.execute_block(else_block)
            return

        if kind == "Repeat":
            count, body = node.children
            repetitions = self.evaluate(count)

            if not isinstance(repetitions, int) or isinstance(repetitions, bool):
                raise TypeError("Loop count must be an integer")

            if repetitions < 0:
                raise ValueError("Loop count cannot be negative")

            for _ in range(repetitions):
                self._tick()
                self.execute_block(body)
            return

        if kind == "Function":
            self.functions[node.value] = node
            return

        if kind == "Try":
            self.execute_try(node)
            return

        raise RuntimeError(f"Unsupported statement: {kind}")

    def execute_try(self, node):
        (error_type, error_variable) = node.value
        try_block, catch_block = node.children

        try:
            self.execute_block(try_block)
        except (ReturnSignal, SyntaxError):
            raise
        except resource_manager.ResourceLimitError:
            raise
        except Exception as error:
            if error_type and not self._matches_error(error, error_type):
                raise

            if error_variable:
                self.scopes.append({
                    error_variable: str(error)
                })
                try:
                    self.execute_block(catch_block)
                finally:
                    self.scopes.pop()
            else:
                self.execute_block(catch_block)

    @staticmethod
    def _matches_error(error, expected):
        aliases = {
            "သုညစားအမှား": "ZeroDivisionError",
            "အမည်အမှား": "NameError",
            "တန်ဖိုးအမှား": "ValueError",
            "အမျိုးအစားအမှား": "TypeError",
            "အညွှန်းအမှား": "IndexError",
            "သော့အမှား": "KeyError",
        }
        expected = aliases.get(expected, expected)
        return any(
            cls.__name__ == expected
            for cls in type(error).__mro__
        )

    def evaluate(self, node):
        kind = node.kind

        if kind in ("Number", "String", "Boolean"):
            return node.value

        if kind == "Identifier":
            return self._lookup(node.value)

        if kind == "UnaryExpression":
            value = self.evaluate(node.children[0])

            if node.value == "not":
                return not value
            if node.value == "-":
                return -value
            if node.value == "+":
                return +value

            raise RuntimeError(f"Unknown unary operator: {node.value}")

        if kind == "BinaryExpression":
            left = self.evaluate(node.children[0])

            if node.value == "and":
                return self.evaluate(node.children[1]) if left else left

            if node.value == "or":
                return left if left else self.evaluate(node.children[1])

            right = self.evaluate(node.children[1])

            operations = {
                "+": lambda a, b: a + b,
                "-": lambda a, b: a - b,
                "*": lambda a, b: a * b,
                "/": lambda a, b: a / b,
                "%": lambda a, b: a % b,
                "==": lambda a, b: a == b,
                "!=": lambda a, b: a != b,
                ">": lambda a, b: a > b,
                "<": lambda a, b: a < b,
                ">=": lambda a, b: a >= b,
                "<=": lambda a, b: a <= b,
            }

            operation = operations.get(node.value)
            if operation is None:
                raise RuntimeError(
                    f"Unknown binary operator: {node.value}"
                )
            return operation(left, right)

        if kind == "FunctionCall":
            return self.call_function(
                node.value,
                [self.evaluate(arg) for arg in node.children],
            )

        raise RuntimeError(f"Unsupported expression: {kind}")

    def call_function(self, name, arguments):
        if "." in name:
            parts = name.split(".")

            if len(parts) != 2:
                raise ValueError(f"Invalid namespace function: {name}")

            namespace, function_name = parts

            namespaces = {
                "math": MATH_FUNCTIONS,
                "string": STRING_FUNCTIONS,
            }

            if namespace not in namespaces:
                raise ValueError(f"Unknown namespace: {namespace}")

            function = namespaces[namespace].get(function_name)

            if function is None:
                raise ValueError(
                    f"Unknown function: {namespace}.{function_name}"
                )

            return function(*arguments)

        if name not in self.functions:
            raise NameError(f"Unknown function: {name}")

        function = self.functions[name]
        parameters, body = function.children
        parameter_names = [item.value for item in parameters.children]

        if len(arguments) != len(parameter_names):
            raise TypeError(
                f"{name} expects {len(parameter_names)} arguments"
            )

        resource_manager.enter_function()
        local_scope = dict(zip(parameter_names, arguments))
        self.scopes.append(local_scope)
        self.function_depth += 1

        try:
            validate_workspace(self._visible_variables())
            try:
                self.execute_block(body)
            except ReturnSignal as result:
                return result.value
            return None
        finally:
            self.function_depth -= 1
            self.scopes.pop()
            resource_manager.leave_function()

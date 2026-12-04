import ast
import argparse
import operator
import os
from stdlib.math_library import MATH_FUNCTIONS
from stdlib.string_library import STRING_FUNCTIONS
from stdlib.list_library import LIST_FUNCTIONS
from stdlib.dict_library import DICT_FUNCTIONS
from stdlib.file_library import FILE_FUNCTIONS
from stdlib.system_library import SYSTEM_FUNCTIONS
from stdlib.path_security import open_file
import sys
from core.localization import get_message, set_current_language
from core.memory_guard import reset_memory_budget
from core import resource_manager
from core.data_guard import validate_workspace, guarded_mutation

CURRENT_LANGUAGE = 'my'
from language_loader import translate_source, load_language

digits = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")
myanmar_digits = str.maketrans("0123456789", "၀၁၂၃၄၅၆၇၈၉")

variables = {}
functions = {}

MAX_EXECUTION_INSTRUCTIONS = 100000
MAX_FUNCTION_RECURSION = 100


ResourceLimitError = resource_manager.ResourceLimitError


_execution_instructions = 0
_function_recursion_depth = 0
_run_depth = 0


def _begin_execution():
    global _execution_instructions, _function_recursion_depth, _run_depth
    if _run_depth == 0:
        _execution_instructions = 0
        _function_recursion_depth = 0
        reset_memory_budget()
    _run_depth += 1


def _end_execution():
    global _run_depth
    _run_depth -= 1


def _tick_instruction():
    global _execution_instructions
    _execution_instructions += 1

    if resource_manager.get_current_context() is not None:
        try:
            resource_manager.consume_instructions()
        except RuntimeError as error:
            if str(error) == "EXECUTION_LIMIT_EXCEEDED":
                raise ResourceLimitError(
                    get_message("EXECUTION_LIMIT_EXCEEDED", CURRENT_LANGUAGE)
                ) from None
            raise
    elif _execution_instructions > MAX_EXECUTION_INSTRUCTIONS:
        raise ResourceLimitError(
            get_message("EXECUTION_LIMIT_EXCEEDED", CURRENT_LANGUAGE)
        )


def _enter_function():
    global _function_recursion_depth

    if resource_manager.get_current_context() is not None:
        try:
            resource_manager.enter_function()
        except RuntimeError as error:
            if str(error) == "RECURSION_LIMIT_EXCEEDED":
                raise ResourceLimitError(
                    get_message("RECURSION_LIMIT_EXCEEDED", CURRENT_LANGUAGE)
                ) from None
            raise
    elif _function_recursion_depth >= MAX_FUNCTION_RECURSION:
        raise ResourceLimitError(
            get_message("RECURSION_LIMIT_EXCEEDED", CURRENT_LANGUAGE)
        )

    _function_recursion_depth += 1


def _leave_function():
    global _function_recursion_depth

    if resource_manager.get_current_context() is not None:
        resource_manager.leave_function()

    _function_recursion_depth -= 1

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

operations = {
    "ပေါင်း": operator.add,
    "နုတ်": operator.sub,
    "မြှောက်": operator.mul,
    "စား": operator.truediv,
}

comparisons = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
}


def calculate(node):
    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.List):
        return [calculate(item) for item in node.elts]

    if isinstance(node, ast.Tuple):
        return tuple(calculate(item) for item in node.elts)

    if isinstance(node, ast.Dict):
        return {
            calculate(key): calculate(value)
            for key, value in zip(node.keys, node.values)
        }

    if isinstance(node, ast.Subscript):
        container = calculate(node.value)
        index = calculate(node.slice)
        return container[index]

    if isinstance(node, ast.Name):
        if node.id == "မှန်":
            return True
        if node.id == "မှား":
            return False
        if node.id not in variables:
            raise NameError("သတ်မှတ်မထားသော အမည်: " + node.id)
        return variables[node.id]

    if isinstance(node, ast.UnaryOp):
        value = calculate(node.operand)

        if isinstance(node.op, ast.Not):
            return not value
        if isinstance(node.op, ast.USub):
            return -value
        if isinstance(node.op, ast.UAdd):
            return +value

        raise ValueError("မသိသော အခြေအနေပြောင်းလဲမှု")

    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            return all(calculate(value) for value in node.values)
        if isinstance(node.op, ast.Or):
            return any(calculate(value) for value in node.values)
        raise ValueError("မသိသော အခြေအနေဆက်စပ်မှု")

    if isinstance(node, ast.BinOp):
        left = calculate(node.left)
        right = calculate(node.right)
        funcs = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
        }
        func = funcs.get(type(node.op))
        if func is None:
            raise ValueError("မသိသော တွက်ချက်မှု")
        return func(left, right)

    if isinstance(node, ast.Compare):
        left = calculate(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            func = comparisons.get(type(op))
            if func is None or not func(left, calculate(comparator)):
                return False
            left = calculate(comparator)
        return True

    if isinstance(node, ast.Call):
        args = [calculate(a) for a in node.args]

        if isinstance(node.func, ast.Attribute):
            if not isinstance(node.func.value, ast.Name):
                raise ValueError("Library ခေါ်ယူမှု မမှန်ပါ")

            library = node.func.value.id
            name = node.func.attr

            if library == "math":
                if name not in MATH_FUNCTIONS:
                    raise ValueError("မသိသော Math Function: " + name)
                return MATH_FUNCTIONS[name](*args)

            if library == "string":
                if name not in STRING_FUNCTIONS:
                    raise ValueError("မသိသော String Function: " + name)
                return STRING_FUNCTIONS[name](*args)

            if library == "list":
                if name not in LIST_FUNCTIONS:
                    raise ValueError("မသိသော List Function: " + name)
                if name in ("append", "remove") and args:
                    return guarded_mutation(
                        variables,
                        args[0],
                        lambda data: LIST_FUNCTIONS[name](data, *args[1:])
                    )
                return LIST_FUNCTIONS[name](*args)

            if library == "dict":
                if name not in DICT_FUNCTIONS:
                    raise ValueError("မသိသော Dictionary Function: " + name)
                if name in ("update", "remove") and args:
                    return guarded_mutation(
                        variables,
                        args[0],
                        lambda data: DICT_FUNCTIONS[name](data, *args[1:])
                    )
                return DICT_FUNCTIONS[name](*args)

            if library == "file":
                if name not in FILE_FUNCTIONS:
                    raise ValueError("မသိသော File Function: " + name)
                return FILE_FUNCTIONS[name](*args)

            if library == "system":
                if name not in SYSTEM_FUNCTIONS:
                    raise ValueError("မသိသော System Function: " + name)
                return SYSTEM_FUNCTIONS[name](*args)

            raise ValueError("မသိသော Library: " + library)

        if not isinstance(node.func, ast.Name):
            raise ValueError("လုပ်ဆောင်ချက် မမှန်ပါ")

        name = node.func.id

        if name == "မေးပါ":
            if len(args) > 1:
                raise ValueError("မေးပါတွင် စာသားတစ်ခုသာ ထည့်နိုင်သည်")
            prompt = str(args[0]) if args else ""
            answer = input(prompt).strip().translate(digits)
            try:
                return int(answer)
            except ValueError:
                try:
                    return float(answer)
                except ValueError:
                    return answer

        if name == "ဖိုင်ဖတ်":
            if len(args) != 1:
                raise ValueError("ဖိုင်ဖတ်တွင် ဖိုင်အမည် ၁ ခု လိုအပ်သည်")
            return FILE_FUNCTIONS["read"](args[0])

        if name in functions:
            params, body = functions[name]
            if len(args) != len(params):
                raise ValueError("Parameter အရေအတွက် မကိုက်ညီပါ")

            _enter_function()
            old_values = variables.copy()
            try:
                candidate_variables = variables.copy()
                candidate_variables.update(dict(zip(params, args)))
                validate_workspace(candidate_variables)
                variables.update(dict(zip(params, args)))
                try:
                    run(body)
                except ReturnSignal as result:
                    return result.value
            finally:
                variables.clear()
                variables.update(old_values)
                _leave_function()
            return None

        if name == "ဖိုင်ရေး":
            if len(args) != 2:
                raise ValueError("ဖိုင်ရေးတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            FILE_FUNCTIONS["write"](args[0], args[1])
            return None

        if name == "ဖိုင်ဖတ်":
            if len(args) != 1:
                raise ValueError("ဖိုင်ဖတ်တွင် ဖိုင်အမည် ၁ ခု လိုအပ်သည်")
            return FILE_FUNCTIONS["read"](args[0])

        if name == "သော့အရေအတွက်":
            if len(args) != 1 or not isinstance(args[0], dict):
                raise ValueError("သော့အရေအတွက်တွင် Dictionary တစ်ခု လိုအပ်သည်")
            return len(args[0])

        if name == "သော့များ":
            if len(args) != 1 or not isinstance(args[0], dict):
                raise ValueError("သော့များတွင် Dictionary တစ်ခု လိုအပ်သည်")
            return list(args[0].keys())

        if name == "မူလတန်ဖိုးယူပါ":
            if len(args) != 3 or not isinstance(args[0], dict):
                raise ValueError("မူလတန်ဖိုးယူပါတွင် Dictionary၊ Key နှင့် မူလတန်ဖိုး လိုအပ်သည်")
            return args[0].get(args[1], args[2])

        if name == "တန်ဖိုးယူပါ":
            if len(args) != 2 or not isinstance(args[0], dict):
                raise ValueError("တန်ဖိုးယူပါတွင် Dictionary နှင့် Key လိုအပ်သည်")
            if args[1] not in args[0]:
                raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
            return args[0][args[1]]

        if name == "တန်ဖိုးများ":
            if len(args) != 1 or not isinstance(args[0], dict):
                raise ValueError("တန်ဖိုးများတွင် Dictionary တစ်ခု လိုအပ်သည်")
            return list(args[0].values())

        if name == "သော့ရှိသလား":
            if len(args) != 2 or not isinstance(args[0], dict):
                raise ValueError("သော့ရှိသလားတွင် Dictionary နှင့် Key လိုအပ်သည်")
            return args[1] in args[0]

        if name == "တန်ဖိုးပြင်ပါ":
            if len(args) != 3 or not isinstance(args[0], dict):
                raise ValueError("တန်ဖိုးပြင်ပါတွင် Dictionary၊ Key နှင့် Value လိုအပ်သည်")
            if args[1] not in args[0]:
                raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
            args[0][args[1]] = args[2]
            return args[0]

        if name == "ဂဏန်း":
            if len(args) != 1:
                raise ValueError("ဂဏန်းတွင် အချက်အလက် ၁ ခု လိုအပ်သည်")
            def to_number(value):
                if isinstance(value, list):
                    return [to_number(item) for item in value]
                try:
                    return int(str(value))
                except ValueError:
                    try:
                        return float(str(value))
                    except ValueError:
                        raise ValueError("ဂဏန်းအဖြစ် ပြောင်းလဲ၍ မရပါ")
            return to_number(args[0])

        if name == "စာသား":
            if len(args) != 1:
                raise ValueError("စာသားတွင် အချက်အလက် ၁ ခု လိုအပ်သည်")
            def to_text(value):
                if isinstance(value, list):
                    return [to_text(item) for item in value]
                return str(value)
            return to_text(args[0])

        if name == "အရှည်":
            if len(args) != 1:
                raise ValueError("အရှည်တွင် စာသားတစ်ခုသာ ထည့်နိုင်သည်")
            return len(str(args[0]))

        if name == "ဖြတ်":
            if len(args) != 3:
                raise ValueError("ဖြတ်တွင် အချက်အလက် ၃ ခု လိုအပ်သည်")
            text, start, end = args
            return str(text)[int(start):int(end)]

        if name == "စာလုံးအကြီး":
            if len(args) != 1:
                raise ValueError("စာလုံးအကြီးတွင် စာသားတစ်ခုသာ ထည့်နိုင်သည်")
            return str(args[0]).upper()

        if name == "စာလုံးအသေး":
            if len(args) != 1:
                raise ValueError("စာလုံးအသေးတွင် စာသားတစ်ခုသာ ထည့်နိုင်သည်")
            return str(args[0]).lower()

        if name == "အစားထိုး":
            if len(args) != 3:
                raise ValueError("အစားထိုးတွင် အချက်အလက် ၃ ခု လိုအပ်သည်")
            return str(args[0]).replace(str(args[1]), str(args[2]))

        if name == "ပါဝင်သလား":
            if len(args) != 2:
                raise ValueError("ပါဝင်သလားတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return str(args[1]) in str(args[0])

        if name == "ရှာဖွေ":
            if len(args) != 2:
                raise ValueError("ရှာဖွေတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return str(args[0]).find(str(args[1]))

        if name == "စတင်သလား":
            if len(args) != 2:
                raise ValueError("စတင်သလားတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return str(args[0]).startswith(str(args[1]))

        if name == "အဆုံးသတ်သလား":
            if len(args) != 2:
                raise ValueError("အဆုံးသတ်သလားတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return str(args[0]).endswith(str(args[1]))

        if name == "ခွဲပါ":
            if len(args) != 2:
                raise ValueError("ခွဲပါတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return str(args[0]).split(str(args[1]))

        if name == "ရွေးပါ":
            if len(args) != 2:
                raise ValueError("ရွေးပါတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            return args[0][int(args[1])]

        if name == "အရေအတွက်":
            if len(args) != 1:
                raise ValueError("အရေအတွက်တွင် အချက်အလက် ၁ ခု လိုအပ်သည်")
            return len(args[0])

        if name == "ထည့်ပါ":
            if len(args) == 2 and isinstance(args[0], list):
                guarded_mutation(variables, args[0], lambda data: data.append(args[1]))
                return args[0]

            if len(args) == 3 and isinstance(args[0], dict):
                guarded_mutation(variables, args[0], lambda data: data.__setitem__(args[1], args[2]))
                return args[0]

            raise ValueError("ထည့်ပါတွင် List အတွက် ၂ ခု၊ Dictionary အတွက် ၃ ခု လိုအပ်သည်")

        if name == "ဖယ်ပါ":
            if len(args) != 2:
                raise ValueError("ဖယ်ပါတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            if not isinstance(args[0], list):
                raise ValueError("ပထမအချက်သည် စာရင်းဖြစ်ရမည်")
            guarded_mutation(variables, args[0], lambda data: data.remove(args[1]))
            return args[0]
        
        if name == "ရှင်းလင်းပါ":
            if len(args) != 1 or not isinstance(args[0], dict):
                raise ValueError("ရှင်းလင်းပါတွင် Dictionary တစ်ခု လိုအပ်သည်")
            guarded_mutation(variables, args[0], lambda data: data.clear())
            return args[0]

        if name == "ဖယ်ရှားပါ":
            if len(args) != 2 or not isinstance(args[0], dict):
                raise ValueError("ဖယ်ရှားပါတွင် Dictionary နှင့် Key လိုအပ်သည်")
            if args[1] not in args[0]:
                raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
            guarded_mutation(variables, args[0], lambda data: data.__delitem__(args[1]))
            return args[0]

        if name == "စီပါ":
            if len(args) != 1 or not isinstance(args[0], list):
                raise ValueError("စီပါတွင် စာရင်းတစ်ခု လိုအပ်သည်")
            return sorted(args[0])

        if name == "ပြောင်းပြန်":
            if len(args) != 1 or not isinstance(args[0], list):
                raise ValueError("ပြောင်းပြန်တွင် စာရင်းတစ်ခု လိုအပ်သည်")
            return list(reversed(args[0]))

        if name == "ပေါင်းစည်းပါ":
            if len(args) != 2 or not all(isinstance(x, dict) for x in args):
                raise ValueError("ပေါင်းစည်းပါတွင် Dictionary ၂ ခု လိုအပ်သည်")
            result = args[0].copy()
            result.update(args[1])
            return result

        if name == "ပေါင်းစည်း":
            if len(args) != 2 or not all(isinstance(x, list) for x in args):
                raise ValueError("ပေါင်းစည်းတွင် စာရင်း ၂ ခု လိုအပ်သည်")
            return args[0] + args[1]

        if name not in operations:
            raise ValueError("မသိသော အမိန့်: " + name)
        if len(args) != 2:
            raise ValueError("ဂဏန်းနှစ်ခု လိုအပ်သည်")
        return operations[name](*args)

    raise ValueError("ဤရေးသားပုံကို မထောက်ပံ့သေးပါ")


def evaluate(expression):
    expression = expression.translate(digits)
    expression = expression.replace("သို့မဟုတ်", "or")
    expression = expression.replace("နှင့်", "and")
    expression = expression.replace("မဟုတ် ", "not ", 1)
    tree = ast.parse(expression, mode="eval")
    return calculate(tree.body)

def _extract_block(lines, start_index, header_indent, error_message):
    body_lines = []
    i = start_index
    block_stack = [header_indent]

    block_headers = (
        "ကြိုးစားပါ",
        "လုပ်ဆောင်ချက် ",
        "ထပ်လုပ် ",
        "အကယ်၍ ",
    )

    while i < len(lines):
        current = lines[i]
        stripped = current.strip()
        current_indent = len(current) - len(current.lstrip())

        if stripped == "ပြီးဆုံး":
            if current_indent != block_stack[-1]:
                raise ValueError("Block indentation မမှန်ပါ")

            block_stack.pop()

            if not block_stack:
                return body_lines, i + 1

            body_lines.append(current)
            i += 1
            continue

        if stripped:
            is_block_header = (
                stripped == "ကြိုးစားပါ"
                or any(stripped.startswith(header)
                       for header in block_headers[1:])
            )

            if is_block_header:
                next_index = i + 1

                while next_index < len(lines) and not lines[next_index].strip():
                    next_index += 1

                if next_index < len(lines):
                    next_line = lines[next_index]
                    next_indent = len(next_line) - len(next_line.lstrip())

                    if next_indent > current_indent:
                        block_stack.append(current_indent)

        body_lines.append(current)
        i += 1

    raise ValueError(error_message)

def _run_internal(source):
    lines = source.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i].strip()
        i += 1

        if not line:
            continue

        _tick_instruction()

        if line == "ကြိုးစားပါ":
            header_indent = len(lines[i - 1]) - len(lines[i - 1].lstrip())
            try_lines = []

            while i < len(lines):
                current = lines[i]
                stripped = current.strip()
                current_indent = len(current) - len(current.lstrip())

                if stripped.startswith("အမှားဖြစ်လျှင်") and current_indent == header_indent:
                    break

                if stripped == "ပြီးဆုံး" and current_indent == header_indent:
                    raise ValueError("ကြိုးစားပါတွင် အမှားဖြစ်လျှင် လိုအပ်သည်")

                try_lines.append(current)
                i += 1

            if i >= len(lines):
                raise ValueError("ကြိုးစားပါတွင် အမှားဖြစ်လျှင် လိုအပ်သည်")

            catch_header = lines[i].strip()
            catch_parts = catch_header.split()[1:]

            error_types = {
                "ZeroDivisionError": ZeroDivisionError,
                "NameError": NameError,
                "ValueError": ValueError,
                "TypeError": TypeError,
                "IndexError": IndexError,
                "KeyError": KeyError,
                "သုညစားအမှား": ZeroDivisionError,
                "အမည်အမှား": NameError,
                "တန်ဖိုးအမှား": ValueError,
                "အမျိုးအစားအမှား": TypeError,
                "နေရာအမှား": IndexError,
                "သော့အမှား": KeyError,
            }

            error_type = None
            error_variable = ""
            if catch_parts and catch_parts[0] in error_types:
                error_type = error_types[catch_parts[0]]
                if len(catch_parts) > 2:
                    raise ValueError("Invalid error variable")
                if len(catch_parts) == 2:
                    error_variable = catch_parts[1]
            elif catch_parts:
                if len(catch_parts) > 1:
                    raise ValueError("Invalid error variable")
                error_variable = catch_parts[0]

            if error_variable and not error_variable.isidentifier():
                raise ValueError("Invalid error variable")
            i += 1
            catch_lines, i = _extract_block(
                lines,
                i,
                header_indent,
                "Error Handling တွင် ပြီးဆုံး လိုအပ်သည်"
            )

            try:
                run("\n".join(try_lines))
            except ReturnSignal:
                raise
            except ResourceLimitError:
                raise
            except Exception as error:
                if error_type and not isinstance(error, error_type):
                    raise
                if error_variable:
                    variables[error_variable] = error_message(error)
                run("\n".join(catch_lines))

        elif line.startswith("လုပ်ဆောင်ချက် "):
            declaration = line[len("လုပ်ဆောင်ချက် "):].strip()
            if "(" in declaration and declaration.endswith(")"):
                name, raw_params = declaration.split("(", 1)
                name = name.strip()
                raw_params = raw_params[:-1].strip()
                params = [x.strip() for x in raw_params.split(",") if x.strip()]
            else:
                name = declaration
                params = []

            if not name.isidentifier() or not all(x.isidentifier() for x in params):
                raise ValueError("လုပ်ဆောင်ချက် အမည် သို့မဟုတ် Parameter မမှန်ပါ")

            header_indent = len(lines[i - 1]) - len(lines[i - 1].lstrip())
            body_lines, i = _extract_block(
                lines,
                i,
                header_indent,
                "လုပ်ဆောင်ချက်တွင် ပြီးဆုံး လိုအပ်သည်"
            )
            functions[name] = (params, "\n".join(body_lines))

        elif line.startswith("သတ်မှတ် "):
            content = line[len("သတ်မှတ် "):]
            name, value = content.split("=", 1)
            variable_name = name.strip()
            variable_value = evaluate(value.strip())
            validate_workspace(variables, variable_name, variable_value)
            variables[variable_name] = variable_value

        elif line.startswith("ထပ်လုပ် "):
            count = evaluate(line[len("ထပ်လုပ် "):])
            if not isinstance(count, int) or count < 0:
                raise ValueError("ထပ်လုပ် အကြိမ်ရေသည် အပေါင်းကိန်းပြည့် ဖြစ်ရမည်")
            if i >= len(lines):
                raise ValueError("ထပ်လုပ် နောက်တွင် လုပ်ဆောင်ချက်လိုအပ်သည်")

            header_indent = len(lines[i - 1]) - len(lines[i - 1].lstrip())
            next_line = lines[i]
            next_indent = len(next_line) - len(next_line.lstrip())

            if next_line.strip() and next_indent > header_indent:
                body_lines, i = _extract_block(
                    lines,
                    i,
                    header_indent,
                    "ထပ်လုပ်တွင် ပြီးဆုံး လိုအပ်သည်"
                )
                body = "\n".join(body_lines)
            else:
                body = lines[i].strip()
                i += 1

            for _ in range(count):
                _tick_instruction()
                run(body)

        elif line.startswith("အကယ်၍ "):
            condition = evaluate(line[len("အကယ်၍ "):])
            header_indent = len(lines[i - 1]) - len(lines[i - 1].lstrip())

            if i >= len(lines):
                raise ValueError("အကယ်၍ အမိန့်နောက်တွင် လုပ်ဆောင်ချက်လိုအပ်သည်")

            next_indent = len(lines[i]) - len(lines[i].lstrip())

            if lines[i].strip() and next_indent > header_indent:
                true_lines = []
                false_lines = []
                has_else = False
                found_end = False

                while i < len(lines):
                    current = lines[i]
                    stripped = current.strip()
                    current_indent = len(current) - len(current.lstrip())

                    if stripped == "မဟုတ်လျှင်" and current_indent == header_indent:
                        has_else = True
                        i += 1
                        break

                    if stripped == "ပြီးဆုံး" and current_indent == header_indent:
                        found_end = True
                        i += 1
                        break

                    true_lines.append(current)
                    i += 1

                if has_else:
                    false_lines, i = _extract_block(
                        lines,
                        i,
                        header_indent,
                        "Block အဆုံးတွင် ပြီးဆုံး လိုအပ်သည်"
                    )
                elif not found_end:
                    raise ValueError("Block အဆုံးတွင် ပြီးဆုံး လိုအပ်သည်")

                if condition:
                    run("\n".join(true_lines))
                elif has_else:
                    run("\n".join(false_lines))

            else:
                true_line = lines[i].strip()
                i += 1

                has_else = i < len(lines) and lines[i].strip() == "မဟုတ်လျှင်"

                if has_else:
                    i += 1
                    if i >= len(lines):
                        raise ValueError("မဟုတ်လျှင် နောက်တွင် လုပ်ဆောင်ချက်လိုအပ်သည်")
                    false_line = lines[i].strip()
                    i += 1
                else:
                    false_line = None

                if condition:
                    run(true_line)
                elif false_line is not None:
                    run(false_line)

        elif line.startswith("ပြန်ပေး(") and line.endswith(")"):
            raise ReturnSignal(evaluate(line[len("ပြန်ပေး("):-1]))

        elif line.startswith("ပြပါ(") and line.endswith(")"):
            result = evaluate(line[5:-1])
            if isinstance(result, (int, float)) and not isinstance(result, bool):
                print(str(result).translate(myanmar_digits))
            else:
                print(result)

        elif "(" in line and line.endswith(")"):
            name, raw_args = line.split("(", 1)
            name = name.strip()

            if name in ("ဖိုင်ရေး", "ဖိုင်ဖတ်", "ထည့်ပါ", "ဖယ်ပါ", "ဖယ်ရှားပါ", "ရှင်းလင်းပါ", "တန်ဖိုးပြင်ပါ"):
                expression = "f(" + raw_args[:-1].strip() + ")"
                parsed = ast.parse(expression.translate(digits), mode="eval")
                args = [calculate(a) for a in parsed.body.args]

                if name == "ထည့်ပါ":
                    if len(args) == 2 and isinstance(args[0], list):
                        guarded_mutation(variables, args[0], lambda data: data.append(args[1]))
                    elif len(args) == 3 and isinstance(args[0], dict):
                        guarded_mutation(variables, args[0], lambda data: data.__setitem__(args[1], args[2]))
                    else:
                        raise ValueError("ထည့်ပါတွင် List အတွက် ၂ ခု၊ Dictionary အတွက် ၃ ခု လိုအပ်သည်")

                elif name == "ဖယ်ပါ":
                    if len(args) != 2 or not isinstance(args[0], list):
                        raise ValueError("ဖယ်ပါတွင် စာရင်းနှင့် အချက်အလက် လိုအပ်သည်")
                    guarded_mutation(variables, args[0], lambda data: data.remove(args[1]))

                elif name == "ဖယ်ရှားပါ":
                    if len(args) != 2 or not isinstance(args[0], dict):
                        raise ValueError("ဖယ်ရှားပါတွင် Dictionary နှင့် Key လိုအပ်သည်")
                    if args[1] not in args[0]:
                        raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
                    guarded_mutation(variables, args[0], lambda data: data.__delitem__(args[1]))

                elif name == "ရှင်းလင်းပါ":
                    if len(args) != 1 or not isinstance(args[0], dict):
                        raise ValueError("ရှင်းလင်းပါတွင် Dictionary တစ်ခု လိုအပ်သည်")
                    guarded_mutation(variables, args[0], lambda data: data.clear())

                elif name == "တန်ဖိုးပြင်ပါ":
                    if len(args) != 3 or not isinstance(args[0], dict):
                        raise ValueError("တန်ဖိုးပြင်ပါတွင် Dictionary၊ Key နှင့် Value လိုအပ်သည်")
                    if args[1] not in args[0]:
                        raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
                    guarded_mutation(variables, args[0], lambda data: data.__setitem__(args[1], args[2]))

                elif name == "ဖိုင်ရေး":
                    if len(args) != 2:
                        raise ValueError("ဖိုင်ရေးတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
                    FILE_FUNCTIONS["write"](args[0], args[1])
                else:
                    if len(args) != 1:
                        raise ValueError("ဖိုင်ဖတ်တွင် ဖိုင်အမည် ၁ ခု လိုအပ်သည်")
                    print(FILE_FUNCTIONS["read"](args[0]))
                continue

            if name not in functions:
                raise ValueError("မသိသော လုပ်ဆောင်ချက်: " + name)

            raw_args = raw_args[:-1].strip()
            args = []
            if raw_args:
                parsed = ast.parse("f(" + raw_args.translate(digits) + ")", mode="eval")
                args = [calculate(a) for a in parsed.body.args]

            params, body = functions[name]
            if len(args) != len(params):
                raise ValueError("Parameter အရေအတွက် မကိုက်ညီပါ")

            _enter_function()
            old_values = variables.copy()
            try:
                candidate_variables = variables.copy()
                candidate_variables.update(dict(zip(params, args)))
                validate_workspace(candidate_variables)
                variables.update(dict(zip(params, args)))
                try:
                    run(body)
                except ReturnSignal:
                    pass
            finally:
                variables.clear()
                variables.update(old_values)
                _leave_function()

        else:
            raise ValueError("နားမလည်သော အမိန့်: " + line)



def run(source):
    with resource_manager.resource_scope():
        _begin_execution()
        try:
            return _run_internal(source)
        finally:
            _end_execution()


class SourceFileSizeError(ValueError):
    def __init__(self, limit_bytes):
        self.limit_bytes = limit_bytes
        super().__init__("SOURCE_FILE_SIZE_LIMIT_EXCEEDED")


def _load_source_file(path):
    limit_bytes = resource_manager.get_current_limits().file_size_bytes

    file_fd = open_file(path, os.O_RDONLY)
    with os.fdopen(file_fd, "rb") as file:
        data = file.read(limit_bytes + 1)

    if len(data) > limit_bytes:
        raise SourceFileSizeError(limit_bytes)

    return data.decode("utf-8")


def error_message(error):
    if isinstance(error, SourceFileSizeError):
        limit = max(1, error.limit_bytes // (1024 * 1024))
        return get_message(
            "FILE_SIZE_LIMIT_EXCEEDED",
            CURRENT_LANGUAGE,
            limit=limit,
        )
    if isinstance(error, MemoryError):
        return str(error)
    if isinstance(error, ZeroDivisionError):
        return get_message("ERROR_ZERO_DIVISION", CURRENT_LANGUAGE)
    if isinstance(error, NameError):
        return get_message("ERROR_NAME", CURRENT_LANGUAGE)
    if isinstance(error, UnicodeDecodeError):
        return get_message("ERROR_ENCODING", CURRENT_LANGUAGE)
    if isinstance(error, ValueError):
        return get_message("ERROR_VALUE", CURRENT_LANGUAGE, detail=str(error))
    if isinstance(error, TypeError):
        return get_message("ERROR_TYPE", CURRENT_LANGUAGE)
    if isinstance(error, IndexError):
        return get_message("ERROR_INDEX", CURRENT_LANGUAGE)
    if isinstance(error, KeyError):
        return get_message("ERROR_KEY", CURRENT_LANGUAGE)
    if isinstance(error, FileNotFoundError):
        return get_message("ERROR_FILE_NOT_FOUND", CURRENT_LANGUAGE)
    if isinstance(error, PermissionError):
        return get_message("ERROR_PERMISSION", CURRENT_LANGUAGE)
    if isinstance(error, IsADirectoryError):
        return get_message("ERROR_IS_DIRECTORY", CURRENT_LANGUAGE)
    if isinstance(error, SyntaxError):
        return get_message("ERROR_SYNTAX", CURRENT_LANGUAGE)
    return get_message("ERROR_UNKNOWN", CURRENT_LANGUAGE, detail=str(error))

def main():
    global CURRENT_LANGUAGE
    parser = argparse.ArgumentParser(
        description="LM LANGUAGE"
    )

    parser.add_argument("file", nargs="?", help="LM source file")
    parser.add_argument(
        "--lang",
        default="my",
        help="Language code: my, en"
    )

    args = parser.parse_args()
    CURRENT_LANGUAGE = args.lang
    set_current_language(args.lang)

    try:
        if args.file:
            source = _load_source_file(args.file)

            translated = translate_source(source, args.lang)
            run(translated)

        else:
            language = load_language(args.lang)
            print("LM LANGUAGE 0.2")
            print(language["name"] + " Programming Language")
            print("--------------------------")

            while True:
                try:
                    source = input("LM > ")

                    if source.strip() in ("ထွက်", "exit"):
                        break

                    translated = translate_source(source, args.lang)
                    run(translated)

                except Exception as error:
                    print("အမှား:", error_message(error))

    except Exception as error:
        print("LM အမှား:", error_message(error))
        sys.exit(1)

if __name__ == "__main__":
    main()

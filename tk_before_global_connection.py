import ast
import operator
import sys

digits = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")
myanmar_digits = str.maketrans("0123456789", "၀၁၂၃၄၅၆၇၈၉")

variables = {}
functions = {}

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
        if isinstance(node.op, ast.Not):
            return not calculate(node.operand)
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
        if not isinstance(node.func, ast.Name):
            raise ValueError("လုပ်ဆောင်ချက် မမှန်ပါ")
        name = node.func.id
        args = [calculate(a) for a in node.args]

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
            with open(str(args[0]), "r", encoding="utf-8") as file:
                return file.read()

        if name in functions:
            params, body = functions[name]
            if len(args) != len(params):
                raise ValueError("Parameter အရေအတွက် မကိုက်ညီပါ")

            old_values = variables.copy()
            variables.update(dict(zip(params, args)))
            try:
                run(body)
            except ReturnSignal as result:
                return result.value
            finally:
                variables.clear()
                variables.update(old_values)
            return None

        if name == "ဖိုင်ရေး":
            if len(args) != 2:
                raise ValueError("ဖိုင်ရေးတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            with open(str(args[0]), "w", encoding="utf-8") as file:
                file.write(str(args[1]))
            return None

        if name == "ဖိုင်ဖတ်":
            if len(args) != 1:
                raise ValueError("ဖိုင်ဖတ်တွင် ဖိုင်အမည် ၁ ခု လိုအပ်သည်")
            with open(str(args[0]), "r", encoding="utf-8") as file:
                return file.read()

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
                args[0].append(args[1])
                return args[0]

            if len(args) == 3 and isinstance(args[0], dict):
                args[0][args[1]] = args[2]
                return args[0]

            raise ValueError("ထည့်ပါတွင် List အတွက် ၂ ခု၊ Dictionary အတွက် ၃ ခု လိုအပ်သည်")

        if name == "ဖယ်ပါ":
            if len(args) != 2:
                raise ValueError("ဖယ်ပါတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
            if not isinstance(args[0], list):
                raise ValueError("ပထမအချက်သည် စာရင်းဖြစ်ရမည်")
            args[0].remove(args[1])
            return args[0]
        
        if name == "ရှင်းလင်းပါ":
            if len(args) != 1 or not isinstance(args[0], dict):
                raise ValueError("ရှင်းလင်းပါတွင် Dictionary တစ်ခု လိုအပ်သည်")
            args[0].clear()
            return args[0]

        if name == "ဖယ်ရှားပါ":
            if len(args) != 2 or not isinstance(args[0], dict):
                raise ValueError("ဖယ်ရှားပါတွင် Dictionary နှင့် Key လိုအပ်သည်")
            if args[1] not in args[0]:
                raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
            del args[0][args[1]]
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

def run(source):
    lines = source.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i].strip()
        i += 1

        if not line:
            continue

        if line == "ကြိုးစားပါ":
            try_lines = []

            while i < len(lines) and not lines[i].strip().startswith("အမှားဖြစ်လျှင်"):
                try_lines.append(lines[i])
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
            catch_lines = []

            while i < len(lines) and lines[i].strip() != "ပြီးဆုံး":
                catch_lines.append(lines[i])
                i += 1

            if i >= len(lines):
                raise ValueError("Error Handling တွင် ပြီးဆုံး လိုအပ်သည်")

            i += 1

            try:
                run("\n".join(try_lines))
            except ReturnSignal:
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

            body_lines = []
            while i < len(lines) and lines[i].strip() != "ပြီးဆုံး":
                body_lines.append(lines[i])
                i += 1

            if i >= len(lines):
                raise ValueError("လုပ်ဆောင်ချက်တွင် ပြီးဆုံး လိုအပ်သည်")

            i += 1
            functions[name] = (params, "\n".join(body_lines))

        elif line.startswith("သတ်မှတ် "):
            content = line[len("သတ်မှတ် "):]
            name, value = content.split("=", 1)
            variables[name.strip()] = evaluate(value.strip())

        elif line.startswith("ထပ်လုပ် "):
            count = evaluate(line[len("ထပ်လုပ် "):])
            if not isinstance(count, int) or count < 0:
                raise ValueError("ထပ်လုပ် အကြိမ်ရေသည် အပေါင်းကိန်းပြည့် ဖြစ်ရမည်")
            if i >= len(lines):
                raise ValueError("ထပ်လုပ် နောက်တွင် လုပ်ဆောင်ချက်လိုအပ်သည်")
            body = lines[i].strip()
            i += 1
            for _ in range(count):
                run(body)

        elif line.startswith("အကယ်၍ "):
            condition = evaluate(line[len("အကယ်၍ "):])

            if i >= len(lines):
                raise ValueError("အကယ်၍ အမိန့်နောက်တွင် လုပ်ဆောင်ချက်လိုအပ်သည်")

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
                        args[0].append(args[1])
                    elif len(args) == 3 and isinstance(args[0], dict):
                        args[0][args[1]] = args[2]
                    else:
                        raise ValueError("ထည့်ပါတွင် List အတွက် ၂ ခု၊ Dictionary အတွက် ၃ ခု လိုအပ်သည်")

                elif name == "ဖယ်ပါ":
                    if len(args) != 2 or not isinstance(args[0], list):
                        raise ValueError("ဖယ်ပါတွင် စာရင်းနှင့် အချက်အလက် လိုအပ်သည်")
                    args[0].remove(args[1])

                elif name == "ဖယ်ရှားပါ":
                    if len(args) != 2 or not isinstance(args[0], dict):
                        raise ValueError("ဖယ်ရှားပါတွင် Dictionary နှင့် Key လိုအပ်သည်")
                    if args[1] not in args[0]:
                        raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
                    del args[0][args[1]]

                elif name == "ရှင်းလင်းပါ":
                    if len(args) != 1 or not isinstance(args[0], dict):
                        raise ValueError("ရှင်းလင်းပါတွင် Dictionary တစ်ခု လိုအပ်သည်")
                    args[0].clear()

                elif name == "တန်ဖိုးပြင်ပါ":
                    if len(args) != 3 or not isinstance(args[0], dict):
                        raise ValueError("တန်ဖိုးပြင်ပါတွင် Dictionary၊ Key နှင့် Value လိုအပ်သည်")
                    if args[1] not in args[0]:
                        raise ValueError("Dictionary တွင် ထို Key မရှိပါ")
                    args[0][args[1]] = args[2]

                elif name == "ဖိုင်ရေး":
                    if len(args) != 2:
                        raise ValueError("ဖိုင်ရေးတွင် အချက်အလက် ၂ ခု လိုအပ်သည်")
                    with open(str(args[0]), "w", encoding="utf-8") as file:
                        file.write(str(args[1]))
                else:
                    if len(args) != 1:
                        raise ValueError("ဖိုင်ဖတ်တွင် ဖိုင်အမည် ၁ ခု လိုအပ်သည်")
                    with open(str(args[0]), "r", encoding="utf-8") as file:
                        print(file.read())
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

            old_values = variables.copy()
            variables.update(dict(zip(params, args)))
            try:
                run(body)
            except ReturnSignal:
                pass
            finally:
                variables.clear()
                variables.update(old_values)

        else:
            raise ValueError("နားမလည်သော အမိန့်: " + line)


def error_message(error):
    if isinstance(error, ZeroDivisionError):
        return "သုညဖြင့် စား၍မရပါ"
    if isinstance(error, NameError):
        return "သတ်မှတ်မထားသော အမည်ကို အသုံးပြုထားသည်"
    if isinstance(error, ValueError):
        return "တန်ဖိုးမှားယွင်းနေသည်: " + str(error)
    if isinstance(error, TypeError):
        return "အချက်အလက်အမျိုးအစား မကိုက်ညီပါ"
    if isinstance(error, IndexError):
        return "စာရင်းအတွင်း ထိုနေရာ မရှိပါ"
    if isinstance(error, KeyError):
        return "Dictionary ထဲတွင် ထိုသော့ မရှိပါ"
    return "အခြားအမှား: " + str(error)

def main():
    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], encoding="utf-8") as file:
                run(file.read())
        except Exception as error:
            print("TK အမှား:", error_message(error))
    else:
        print("TK LANGUAGE 0.2")
        print("မြန်မာ Programming Language")
        print("--------------------------")
        while True:
            try:
                source = input("TK > ")
                if source.strip() == "ထွက်":
                    break
                run(source)
            except Exception as error:
                print("အမှား:", error_message(error))

if __name__ == "__main__":
    main()

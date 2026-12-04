import ast
import operator
import sys

digits = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")
myanmar_digits = str.maketrans("0123456789", "၀၁၂၃၄၅၆၇၈၉")

variables = {}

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

    if isinstance(node, ast.Name):
        if node.id not in variables:
            raise ValueError("သတ်မှတ်မထားသော အမည်: " + node.id)
        return variables[node.id]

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
        if name not in operations:
            raise ValueError("မသိသော အမိန့်: " + name)
        args = [calculate(a) for a in node.args]
        if len(args) != 2:
            raise ValueError("ဂဏန်းနှစ်ခု လိုအပ်သည်")
        return operations[name](*args)

    raise ValueError("ဤရေးသားပုံကို မထောက်ပံ့သေးပါ")

def evaluate(expression):
    expression = expression.translate(digits)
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

        if line.startswith("သတ်မှတ် "):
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

        elif line.startswith("ပြပါ(") and line.endswith(")"):
            result = evaluate(line[5:-1])
            if isinstance(result, (int, float)) and not isinstance(result, bool):
                print(str(result).translate(myanmar_digits))
            else:
                print(result)

        else:
            raise ValueError("နားမလည်သော အမိန့်: " + line)

def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as file:
            run(file.read())
    else:
        print("TK LANGUAGE 0.1")
        print("မြန်မာ Programming Language")
        print("--------------------------")
        while True:
            try:
                source = input("TK > ")
                if source.strip() == "ထွက်":
                    break
                run(source)
            except Exception as error:
                print("အမှား:", error)

if __name__ == "__main__":
    main()

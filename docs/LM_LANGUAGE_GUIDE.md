# LM LANGUAGE Developer Guide

**Version:** 0.2
**Project:** LAY MYO TECHNOLOGY

## 1. Introduction

LM LANGUAGE is an early-stage multilingual programming language interpreter.

It is designed to allow developers to write programs using different human languages.

Currently supported languages:
- English
- Myanmar

## 2. Requirements

- Python 3
- No external Python packages are currently required.

## 3. Getting Started

Clone the repository:

```bash
git clone https://github.com/laychin45-alt/LAY-MYO.git
cd LAY-MYO
```

Run the interpreter using Myanmar syntax:

```bash
python tk.py
```

Run using English syntax:

```bash
python tk.py --lang en
```

Run a source file:

```bash
python tk.py your_file.tk
```

## 4. Variables and Output

English:

```text
let name = "LAY MYO"
let number = 100
print(name)
print(number)
```

Myanmar:

```text
သတ်မှတ် အမည် = "LAY MYO"
သတ်မှတ် ဂဏန်း = ၁၀၀
ပြပါ(အမည်)
ပြပါ(ဂဏန်း)
```

## 5. Conditional Statements

English:

```text
let age = 20

if age > 18
print("Adult")
else
print("Young")
```

Myanmar:

```text
သတ်မှတ် age = ၂၀

အကယ်၍ age >= ၁၈
    ပြပါ("Adult")
မဟုတ်လျှင်
    ပြပါ("Young")
ပြီးဆုံး
```

## 6. Loops

English:

```text
repeat 3
print("Hello LM")
```

Myanmar:

```text
ထပ်လုပ် ၃
    ပြပါ("မင်္ဂလာပါ LM")
ပြီးဆုံး
```

## 7. Functions

English:

```text
function greet(name)
print(name)
end

greet("Hello from LM")
```

Return values:

```text
function add(a, b)
return(a + b)
end

let result = add(10, 20)
print(result)
```

## 8. Standard Libraries

LM LANGUAGE currently provides six standard libraries.

### Math

```text
print(math.sqrt(25))
print(math.pow(2, 3))
print(math.factorial(5))
```

Available functions:
- sqrt
- pow
- round
- abs
- floor
- ceil
- factorial
- sin
- cos
- tan
- log
- log10
- radians
- degrees

### String

```text
print(string.length("LAY MYO"))
print(string.upper("lay myo"))
print(string.lower("LAY MYO"))
print(string.replace("hello world", "world", "LM"))
```

Available functions:
- length
- upper
- lower
- replace
- contains
- find
- startswith
- endswith
- split
- slice

### List

```text
print(list.append([1, 2, 3], 4))
print(list.sort([5, 2, 8, 1]))
print(list.sum([10, 20, 30]))
```

Available functions:
- append
- remove
- sort
- reverse
- count
- contains
- index
- sum
- max
- min

### Dictionary

```text
print(dict.keys({"name": "LM", "version": 1}))
print(dict.get({"name": "LM"}, "name"))
print(dict.length({"a": 1, "b": 2}))
```

Available functions:
- keys
- values
- get
- update
- remove
- contains
- length
- merge

### File

```text
write_file("note.txt", "Hello LM")
let message = read_file("note.txt")
print(message)
```

Available functions:
- exists
- read
- write
- append
- delete
- size

### System

```text
print(system.platform())
print(system.python_version())
print(system.cwd())
print(system.list_dir("."))
print(system.time())
```

Available functions:
- platform
- python_version
- cwd
- list_dir
- make_dir
- time

## 9. Error Handling

LM LANGUAGE includes an error reporting system for common programming errors, including:

- Syntax errors
- Name errors
- Type errors
- File errors
- Index errors
- Key errors
- Division by zero

## 10. Project Status

LM LANGUAGE 0.2 is an early-stage interpreter prototype.

It is not yet a production-ready compiler.

Features and documentation may change as development continues.

## 11. Project Vision

LAY MYO TECHNOLOGY aims to develop:

- Multilingual programming support
- A more powerful language runtime
- Developer tools and libraries
- Offline and online development capabilities
- Future AI technology integration
- An international developer ecosystem


## 12. Nested Blocks and Automated Testing

### Nested Blocks

LM LANGUAGE supports nested loops, nested If/Else blocks, nested Try/Catch blocks, and nested blocks inside functions. The parser checks block indentation and reports errors for invalid indentation or missing block terminators.

### Automated Testing

Run the test suite using `python run_tests.py`.

The test runner includes 22 test entries: 3 basic interpreter tests, 11 nested-block regression tests, 3 parser error tests, 1 English language test, 1 path traversal security test, 1 memory protection test suite, 1 resource manager test suite, and 1 resource integration test suite.

Passing tests do not guarantee complete correctness or production readiness.

---

**LAY MYO TECHNOLOGY**

Building technology step by step.

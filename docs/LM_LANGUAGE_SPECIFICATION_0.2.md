

0
0
+0

0
0

0

+x
# LM LANGUAGE Specification 0.2

**Project:** LM TECHNOLOGY
**Organization:** LAY MYO
**Product:** LM LANGUAGE
**Version:** 0.2
**Status:** Development

---

## 1. Introduction

LM LANGUAGE is an independent programming language project developed under LAY MYO TECHNOLOGY.

Its goal is to provide a programming language that supports Myanmar and English source code through a modular language architecture.

LM LANGUAGE currently uses a Python-based interpreter. It is under active development and is not yet a production-ready compiler.

## 2. Design Principles

LM LANGUAGE follows these principles:

1. Simple and readable syntax.
2. Myanmar and English language support.
3. Modular architecture.
4. Safe execution and resource protection.
5. Consistent error handling.
6. Testable and maintainable source code.
7. Expandability for future language packs.

## 3. System Architecture

The current system contains these main components:

- **LM Interpreter:** Executes LM LANGUAGE source code.
- **Language Loader:** Loads language-pack JSON files.
- **Core Registry:** Stores and validates command translations.
- **Language Packs:** Provide Myanmar and English keywords and messages.
- **Standard Libraries:** Provide built-in programming utilities.
- **Security Modules:** Protect files, memory, data and execution resources.
- **Test Runner:** Runs automated tests.

## 4. Language Support

### 4.1 Myanmar

Myanmar is the interpreter's core language.

### 4.2 English

English source keywords are translated into the Myanmar core syntax before execution.

### 4.3 Future Languages

Additional language packs may be developed in the future.

A new language must be tested for keyword translation, syntax compatibility and error messages before being considered supported.

---+0

## 5. Basic Syntax
- Variables: Use သတ်မှတ် to create or assign variables.
- Output: Use ပြပါ(...) to display values.
- Conditions: Use အကယ်၍ followed by a condition, with optional မဟုတ်လျှင် branch.
- Loops: Use ထပ်လုပ် followed by a non-negative integer to repeat statements.
- Functions: Use လုပ်ဆောင်ချက် to define functions and ပြန်ပေး(...) to return values.
- Error Handling: Use ကြိုးစားပါ and အမှားဖြစ်လျှင် to handle runtime errors.
## 6. Data Types
- Numbers: Supports integer and floating-point values.
- Strings: Supports text values.
- Booleans: Supports true (မှန်) and false (မှား) values.
- Lists: Supports ordered collections of values.
- Tuples: Supports ordered, immutable collections of values.
- Dictionaries: Supports key-value collections.
## 7. Operators and Expressions
- Arithmetic: Supports addition (+), subtraction (-), multiplication (*) and division (/).
- Comparisons: Supports equality, inequality and relational comparisons.
- Logical Operators: Supports and (နှင့်), or (သို့မဟုတ်) and not (မဟုတ်).
- Collection Access: Supports indexing and accessing list and dictionary values.
- Function Calls: Supports calling built-in functions and standard library functions.
## 8. Security and Resource Protection
- File Security: Uses safe path validation to restrict file access.
- Memory Protection: Applies memory limits to protect execution resources.
- Execution Limits: Restricts execution to 100,000 instructions and function recursion to 100 levels.
- Data Protection: Applies limits to string length, collection sizes and logical data usage.
## 9. Testing and Quality Assurance
- Automated Tests: Run the test suite using python run_tests.py.
- Test Coverage: Includes interpreter, parser, language, security and resource protection tests.
- Quality Assurance: Passing tests do not guarantee complete correctness or production readiness.
## 10. Standard Libraries
- Available Libraries: Math, String, List, Dictionary, File and System.
- Library Security: Uses guarded mutation and resource protection for supported operations.
## 11. Execution Model
- Interpreter: LM LANGUAGE currently uses a Python-based interpreter.
- Source Translation: Converts supported language keywords into the Myanmar core syntax before execution.
- Execution Process: Parses expressions using Python AST and executes supported LM LANGUAGE statements.

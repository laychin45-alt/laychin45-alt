import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).parent

TESTS = {
    "test_data_types.tk": [
        "၃၅",
        "100",
        "[1, 2, 3]"
    ],

    "test_dictionary_all.tk": [
        "မောင်မောင်",
        "၂",
        "True",
        "ရန်ကုန်",
        "၃၀",
        "['အမည်', 'အသက်']",
        "{}"
    ],

    "test_list_tools.tk": [
        "['1', '2', '3']",
        "['2', '1', '3']",
        "['3', '1', '2', '4', '5']"
    ]
}

REGRESSION_TESTS = {
    "audit_function_nested.tk": [
        "INSIDE IF", "AFTER IF"
    ],
    "audit_function_if_else.tk": [
        "ADULT", "FUNCTION END", "MINOR", "FUNCTION END"
    ],
    "audit_function_loop.tk": [
        "LOOP WORKS", "LOOP WORKS", "LOOP WORKS", "AFTER LOOP"
    ],
    "audit_function_try.tk": [
        "ERROR CAUGHT", "FUNCTION CONTINUES"
    ],
    "audit_recursion.tk": ["၁၂၀"],
    "audit_nested_try_catch.tk": [
        "INNER CAUGHT", "OUTER CONTINUES"
    ],
    "audit_nested_if_loop.tk": [
        "OUTER START", "INNER IF",
        "INNER LOOP", "INNER LOOP", "OUTER END",
        "OUTER START", "INNER IF",
        "INNER LOOP", "INNER LOOP", "OUTER END",
        "FUNCTION END"
    ],
    "audit_nested_loop.tk": [
        "OUTER LOOP", "INNER LOOP", "INNER LOOP",
        "OUTER LOOP", "INNER LOOP", "INNER LOOP",
        "FUNCTION END"
    ],
    "audit_nested_if_else_loop.tk": [
        "TRUE BRANCH", "TRUE LOOP", "TRUE LOOP", "FUNCTION END"
    ],
    "audit_nested_else_loop.tk": [
        "FALSE BRANCH", "FALSE LOOP", "FALSE LOOP", "FUNCTION END"
    ],
    "audit_nested_try_if_loop.tk": [
        "ERROR CAUGHT", "CATCH LOOP", "CATCH LOOP", "FUNCTION END"
    ],
}

ERROR_TESTS = {
    "audit_bad_indent.tk": "Block indentation မမှန်ပါ",
    "audit_missing_end.tk": "လုပ်ဆောင်ချက်တွင် ပြီးဆုံး လိုအပ်သည်",
    "audit_extra_end.tk": "နားမလည်သော အမိန့်: ပြီးဆုံး",
}


def run_test(filename, expected, language=None):
    path = PROJECT_DIR / filename

    if not path.is_file():
        return False, "TEST FILE NOT FOUND"

    try:
        result = subprocess.run(
            [
                sys.executable,
                str(PROJECT_DIR / "tk.py"),
                *(["--lang", language] if language else []),
                str(path),
            ],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15
        )
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"
    except Exception as error:
        return False, str(error)

    actual = result.stdout.splitlines()

    if result.returncode != 0:
        return False, f"EXIT CODE: {result.returncode}"

    if result.stderr.strip():
        return False, f"STDERR: {result.stderr.strip()}"

    if actual != expected:
        return False, (
            f"OUTPUT MISMATCH\n"
            f"Expected: {expected}\n"
            f"Actual:   {actual}"
        )

    return True, "OUTPUT MATCHED"



def run_security_test(filename, expected_error):
    path = PROJECT_DIR / filename
    if not path.is_file():
        return False, "TEST FILE NOT FOUND"

    try:
        result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "tk.py"), str(path)],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
    except Exception as error:
        return False, str(error)

    output = result.stdout + result.stderr

    if result.returncode == 0:
        return False, "SECURITY CHECK FAILED: access was not blocked"
    if expected_error not in output:
        return False, f"EXPECTED SECURITY ERROR NOT FOUND: {output.strip()}"

    outside_file = PROJECT_DIR.parent / "outside_lm_test.txt"
    if outside_file.exists():
        return False, "SECURITY CHECK FAILED: outside file exists"

    return True, "UNAUTHORIZED PATH BLOCKED"


def run_error_test(filename, expected_error):
    path = PROJECT_DIR / filename
    if not path.is_file():
        return False, "TEST FILE NOT FOUND"

    try:
        result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "tk.py"), str(path)],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
    except Exception as error:
        return False, str(error)

    output = result.stdout + result.stderr

    if "LM အမှား:" not in output:
        return False, f"LM ERROR NOT FOUND: {output.strip()}"

    if expected_error not in output:
        return False, f"EXPECTED ERROR NOT FOUND: {output.strip()}"

    return True, "EXPECTED ERROR DETECTED"


def main():

    passed = 0
    failed = 0

    print("================================")
    print(" LM LANGUAGE AUTOMATED TEST V2")
    print("================================")

    for filename, expected in TESTS.items():
        success, message = run_test(filename, expected)

        if success:
            passed += 1
            print(f"[PASS] {filename}")
        else:
            failed += 1
            print(f"[FAIL] {filename}")
            print(message)


    print("\nNESTED BLOCK REGRESSION TESTS")
    for filename, expected in REGRESSION_TESTS.items():
        success, message = run_test(filename, expected)
        if success:
            passed += 1
            print(f"[PASS] {filename}")
        else:
            failed += 1
            print(f"[FAIL] {filename}")
            print(message)

    print("\nPARSER ERROR TESTS")
    for filename, expected in ERROR_TESTS.items():
        success, message = run_error_test(filename, expected)
        if success:
            passed += 1
            print(f"[PASS] {filename}")
        else:
            failed += 1
            print(f"[FAIL] {filename}")
            print(message)

    print("\nENGLISH LANGUAGE TEST")
    success, message = run_test(
        "test_english.tk",
        ["၂၅", "၃၅"],
        language="en",
    )
    if success:
        passed += 1
        print("[PASS] test_english.tk")
    else:
        failed += 1
        print("[FAIL] test_english.tk")
        print(message)

    print("\nPATH TRAVERSAL SECURITY TEST")
    success, message = run_security_test(
        "test_path_traversal.tk",
        "ဖိုင်အသုံးပြုရန် ခွင့်ပြုချက် မရှိပါ။",
    )
    if success:
        passed += 1
        print("[PASS] test_path_traversal.tk")
    else:
        failed += 1
        print("[FAIL] test_path_traversal.tk")
        print(message)

    print("\nV2 MEMORY PROTECTION TESTS")
    try:
        v2_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_memory_protection_v2.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(v2_result.stdout)
        print(v2_result.stderr)
        if v2_result.returncode == 0:
            passed += 1
            print("[PASS] test_memory_protection_v2.py")
        else:
            failed += 1
            print("[FAIL] test_memory_protection_v2.py")
            print(v2_result.stderr)
    except Exception as error:
        failed += 1
        print("[FAIL] test_memory_protection_v2.py:", error)

    print("\nPATH SECURITY RACE TESTS")
    try:
        race_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_path_security_race.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(race_result.stdout)
        if race_result.stderr.strip():
            print(race_result.stderr)
        if race_result.returncode == 0:
            passed += 1
            print("[PASS] test_path_security_race.py")
        else:
            failed += 1
            print("[FAIL] test_path_security_race.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_path_security_race.py:", error)

    print("\nRESOURCE MANAGER TESTS")
    try:
        resource_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_resource_manager.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(resource_result.stdout)
        if resource_result.stderr.strip():
            print(resource_result.stderr)

        if resource_result.returncode == 0:
            passed += 1
            print("[PASS] test_resource_manager.py")
        else:
            failed += 1
            print("[FAIL] test_resource_manager.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_resource_manager.py:", error)

    print("\nRESOURCE INTEGRATION TESTS")
    try:
        integration_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_resource_integration.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(integration_result.stdout)
        if integration_result.stderr.strip():
            print(integration_result.stderr)

        if integration_result.returncode == 0:
            passed += 1
            print("[PASS] test_resource_integration.py")
        else:
            failed += 1
            print("[FAIL] test_resource_integration.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_resource_integration.py:", error)

    print("\nREGISTRY TESTS")
    try:
        registry_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_registry.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(registry_result.stdout)
        if registry_result.stderr.strip():
            print(registry_result.stderr)

        if registry_result.returncode == 0:
            passed += 1
            print("[PASS] test_registry.py")
        else:
            failed += 1
            print("[FAIL] test_registry.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_registry.py:", error)

    print("\nUNICODE LEXER TESTS")
    try:
        lexer_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_lexer.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(lexer_result.stdout)
        if lexer_result.stderr.strip():
            print(lexer_result.stderr)
        if lexer_result.returncode == 0:
            passed += 1
            print("[PASS] test_lexer.py")
        else:
            failed += 1
            print("[FAIL] test_lexer.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_lexer.py:", error)


    print("\nPARSER FOUNDATION TESTS")
    try:
        parser_result = subprocess.run(
            [sys.executable, str(PROJECT_DIR / "test_parser.py")],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        print(parser_result.stdout)
        if parser_result.stderr.strip():
            print(parser_result.stderr)
        if parser_result.returncode == 0:
            passed += 1
            print("[PASS] test_parser.py")
        else:
            failed += 1
            print("[FAIL] test_parser.py")
    except Exception as error:
        failed += 1
        print("[FAIL] test_parser.py:", error)

    print("\n================================")
    print(f"TOTAL: {passed + failed}")
    print(f"PASSED: {passed}")
    print(f"FAILED: {failed}")
    print("================================")

    return 1 if failed else 0
if __name__ == "__main__":
    sys.exit(main())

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


def run_test(filename, expected):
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


def main():
    passed = 0
    failed = 0

    print("================================")
    print(" TK LANGUAGE AUTOMATED TEST V1")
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

    print("\n================================")
    print(f"TOTAL: {passed + failed}")
    print(f"PASSED: {passed}")
    print(f"FAILED: {failed}")
    print("================================")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

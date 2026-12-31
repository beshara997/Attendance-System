import json
import subprocess
import sys

HARNESS = """
import json, sys
data = json.load(sys.stdin)
space = {}
exec(data["code"], space)
results = []
for args in data["args"]:
    try:
        value = space[data["name"]](*args)
        json.dumps(value)
    except Exception:
        value = None
    results.append(value)
print()
print(json.dumps(results))
"""


def run_tests(code, name, tests):
    data = json.dumps(
        {"code": code, "name": name, "args": [t["args"] for t in tests]}
    )
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-c", HARNESS],
            input=data, capture_output=True, text=True, timeout=5,
        )
        outputs = json.loads(result.stdout.splitlines()[-1])
        passed = sum(o == t["expected"] for o, t in zip(outputs, tests))
    except (subprocess.TimeoutExpired, IndexError, ValueError, TypeError):
        passed = 0
    return passed, len(tests)


if __name__ == "__main__":
    code = "def add(a, b):\n    return a + b"
    tests = [{"args": [1, 2], "expected": 3}, {"args": [2, 2], "expected": 5}]
    print(run_tests(code, "add", tests))
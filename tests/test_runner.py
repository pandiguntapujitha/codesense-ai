from core.runner import run_code, compare
from core.llm_client import parse_json


def test_run_ok():
    assert run_code("print(2+2)")["stdout"].strip() == "4"


def test_run_error_captured():
    r = run_code("1/0")
    assert r["returncode"] != 0 and "ZeroDivisionError" in r["stderr"]


def test_timeout():
    assert run_code("while True: pass", timeout=1)["timed_out"]


def test_compare_speedup():
    slow = "def f(n):\n    s=''\n    for i in range(n): s += str(i)\n    return s\n"
    fast = "def f(n):\n    return ''.join(map(str, range(n)))\n"
    r = compare(slow, fast, "f(2000)", repeat=3, number=20)
    assert r["ok"] and r["optimized_ms"] > 0


def test_parse_json_with_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}

from core.runner import run_code, compare, benchmark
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
    r = compare(slow, fast, "f(2000)", repeat=2)
    assert r["ok"] and r["optimized_ms"] > 0


def test_parse_json_with_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_benchmark_ignores_crashing_demo_code():
    src = "def f(n):\n    return sum(range(n))\n\nprint(1/0)\n"
    r = benchmark(src, "f(100)", repeat=2)
    assert r["ok"] and r["ms_per_call"] > 0

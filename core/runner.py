"""Run user code in a separate process with a timeout, and benchmark functions."""
import subprocess
import sys
import tempfile
import time
import os


def run_code(source: str, timeout: float = 5.0, stdin: str = "") -> dict:
    """Execute source in a child Python process. Returns stdout, stderr, return code and time."""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(source)
        path = f.name
    start = time.perf_counter()
    try:
        p = subprocess.run([sys.executable, "-I", path], input=stdin, capture_output=True,
                           text=True, timeout=timeout)
        result = {"stdout": p.stdout, "stderr": p.stderr, "returncode": p.returncode, "timed_out": False}
    except subprocess.TimeoutExpired as e:
        result = {"stdout": e.stdout or "", "stderr": f"Timed out after {timeout}s", "returncode": -1,
                  "timed_out": True}
    finally:
        os.unlink(path)
    result["seconds"] = round(time.perf_counter() - start, 4)
    return result


def benchmark(source: str, call: str, repeat: int = 5, number: int = 100, timeout: float = 30.0) -> dict:
    """Time `call` (e.g. 'f(1000)') after executing `source`. Returns best per-call time in ms."""
    harness = (source + "\n\nimport timeit as _t\n"
               f"_r = min(_t.repeat({call!r}, globals=globals(), repeat={repeat}, number={number}))\n"
               f"print(_r / {number} * 1000)\n")
    out = run_code(harness, timeout=timeout)
    if out["returncode"] != 0:
        return {"ok": False, "error": out["stderr"].strip().splitlines()[-1:] or ["unknown error"]}
    return {"ok": True, "ms_per_call": float(out["stdout"].strip().splitlines()[-1])}


def compare(original: str, optimized: str, call: str, **kw) -> dict:
    a, b = benchmark(original, call, **kw), benchmark(optimized, call, **kw)
    if not (a["ok"] and b["ok"]):
        return {"ok": False, "original": a, "optimized": b}
    return {"ok": True, "original_ms": a["ms_per_call"], "optimized_ms": b["ms_per_call"],
            "speedup": round(a["ms_per_call"] / b["ms_per_call"], 2) if b["ms_per_call"] else None}

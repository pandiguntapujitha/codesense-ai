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


def benchmark(source: str, call: str, repeat: int = 3, timeout: float = 60.0) -> dict:
    """Time `call` (e.g. 'f(1000)') after loading `source`. Returns best per-call time in ms.

    The number of calls per measurement is chosen automatically (timeit.autorange),
    so slow code is timed a few times and fast code many times.
    """
    # Load the user's functions; ignore errors from their top-level demo code
    # (e.g. a print that crashes) so the function itself can still be timed.
    harness = (f"_src = {source!r}\n"
               "import contextlib as _c, io as _io\n"
               "with _c.redirect_stdout(_io.StringIO()):\n"
               "    try:\n        exec(compile(_src, '<code>', 'exec'), globals())\n"
               "    except Exception:\n        pass\n"
               "import timeit as _t\n"
               f"_tm = _t.Timer({call!r}, globals=globals())\n"
               "_n, _ = _tm.autorange()\n"
               f"_best = min(_tm.repeat(repeat={repeat}, number=_n)) / _n\n"
               "print('RESULT', _best * 1000)\n")
    out = run_code(harness, timeout=timeout)
    lines = [l for l in out["stdout"].splitlines() if l.startswith("RESULT ")]
    if out["returncode"] != 0 or not lines:
        return {"ok": False, "error": (out["stderr"].strip().splitlines() or ["unknown error"])[-1:]}
    return {"ok": True, "ms_per_call": float(lines[-1].split()[1])}


def compare(original: str, optimized: str, call: str, **kw) -> dict:
    a, b = benchmark(original, call, **kw), benchmark(optimized, call, **kw)
    if not (a["ok"] and b["ok"]):
        return {"ok": False, "original": a, "optimized": b}
    return {"ok": True, "original_ms": a["ms_per_call"], "optimized_ms": b["ms_per_call"],
            "speedup": round(a["ms_per_call"] / b["ms_per_call"], 2) if b["ms_per_call"] else None}

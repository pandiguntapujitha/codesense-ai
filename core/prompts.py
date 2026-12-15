"""Prompt templates. The model is asked for strict JSON so the app can parse it."""

SYSTEM = (
    "You are a senior Python reviewer. You find bugs, explain them simply for a student, "
    "and suggest faster code. Only report problems you can point to in the code. "
    "If you are unsure, say so in 'notes'. Reply with JSON only, no markdown."
)

SCHEMA = """{
  "summary": "one sentence on what the code does",
  "bugs": [{"line": 0, "problem": "", "fix": ""}],
  "optimizations": [{"line": 0, "idea": "", "complexity_before": "", "complexity_after": ""}],
  "fixed_code": "full corrected and optimized code",
  "notes": ""
}"""

FEW_SHOT_INPUT = "def avg(xs):\n    return sum(xs) / len(xs)\n"
FEW_SHOT_OUTPUT = ('{"summary": "Returns the mean of a list.", "bugs": [{"line": 2, '
                   '"problem": "ZeroDivisionError when the list is empty.", "fix": "Return 0 or raise ValueError '
                   'if not xs."}], "optimizations": [], "fixed_code": "def avg(xs):\\n    if not xs:\\n        '
                   'raise ValueError(\\"empty list\\")\\n    return sum(xs) / len(xs)\\n", "notes": ""}')


def build_messages(code: str, static_issues: list, run_result: dict | None) -> list:
    context = []
    if static_issues:
        context.append("Static analyser findings:\n" + "\n".join(
            f"- line {i['line']}: [{i['kind']}] {i['message']}" for i in static_issues))
    if run_result and run_result.get("stderr"):
        context.append("Error when the code was run:\n" + run_result["stderr"][-1500:])
    user = (f"Review this Python code.\n\n```python\n{code}\n```\n\n"
            + ("\n\n".join(context) + "\n\n" if context else "")
            + f"Return JSON in exactly this shape:\n{SCHEMA}")
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Review this Python code.\n\n```python\n{FEW_SHOT_INPUT}```"},
        {"role": "assistant", "content": FEW_SHOT_OUTPUT},
        {"role": "user", "content": user},
    ]

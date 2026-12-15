"""Review every .py file in a folder in parallel and write a CSV summary (python -m core.batch <folder>)."""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from core.analyzer import analyze


def review_file(path: Path, use_llm: bool) -> dict:
    src = path.read_text(encoding="utf-8", errors="replace")
    issues = [i.to_dict() for i in analyze(src)]
    row = {"file": str(path), "lines": src.count("\n") + 1, "static_issues": len(issues),
           "kinds": ";".join(sorted({i["kind"] for i in issues})), "llm_bugs": "", "error": ""}
    if use_llm:
        try:
            from core.llm_client import review
            from core.prompts import build_messages
            row["llm_bugs"] = len(review(build_messages(src, issues, None)).get("bugs", []))
        except Exception as e:  # keep going: one bad file must not stop the batch
            row["error"] = str(e)[:200]
    return row


def run(folder: str, out: str = "batch_report.csv", workers: int = 4, use_llm: bool = False) -> list:
    files = sorted(Path(folder).rglob("*.py"))
    rows = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(review_file, f, use_llm) for f in files]
        for fut in as_completed(futures):
            rows.append(fut.result())
    rows.sort(key=lambda r: r["file"])
    if rows:
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return rows


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "samples"
    rows = run(folder, use_llm="--llm" in sys.argv)
    for r in rows:
        print(f"{r['file']:<35} {r['static_issues']:>3} issues  {r['kinds']}")

from core.batch import run


def test_batch_reviews_samples_folder(tmp_path):
    out = tmp_path / "report.csv"
    rows = run("samples", out=str(out), workers=2)
    counts = {r["file"].split("/")[-1].split("\\")[-1]: r["static_issues"] for r in rows}
    assert counts["buggy_duplicates.py"] == 3
    assert counts["fixed_duplicates.py"] == 0
    assert counts["report_builder.py"] == 6
    assert out.exists() and "static_issues" in out.read_text()

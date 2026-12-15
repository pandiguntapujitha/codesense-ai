"""CodeSense AI - Streamlit front end. Run: streamlit run app.py"""
import streamlit as st

from core.analyzer import analyze
from core.runner import run_code, compare
from core.prompts import build_messages

st.set_page_config(page_title="CodeSense AI", page_icon="🧠", layout="wide")
st.title("🧠 CodeSense AI")
st.caption("LLM-powered Python debugging and optimization assistant")

with st.sidebar:
    st.header("Options")
    run_first = st.checkbox("Run the code to capture errors", value=True)
    use_cache = st.checkbox("Use response cache", value=True)
    bench_call = st.text_input("Benchmark call (optional)", placeholder="e.g. find_duplicates(list(range(2000)))")
    uploaded = st.file_uploader("…or upload a .py file", type=["py"])

default = uploaded.read().decode("utf-8", "replace") if uploaded else ""
code = st.text_area("Paste Python code", value=default, height=320)

if st.button("Analyze", type="primary") and code.strip():
    issues = [i.to_dict() for i in analyze(code)]
    run = run_code(code) if run_first else None

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Static analysis")
        if issues:
            st.dataframe(issues, use_container_width=True)
        else:
            st.success("No static issues found.")
    with c2:
        st.subheader("Execution")
        if run is None:
            st.info("Execution skipped.")
        elif run["returncode"] == 0:
            st.success(f"Ran in {run['seconds']} s")
            st.code(run["stdout"][-2000:] or "(no output)")
        else:
            st.error("The code raised an error")
            st.code(run["stderr"][-2000:])

    st.subheader("AI review")
    try:
        from core.llm_client import review
        with st.spinner("Asking the model…"):
            result = review(build_messages(code, issues, run), use_cache=use_cache)
    except Exception as e:
        st.error(f"AI review unavailable: {e}")
        st.stop()

    st.write(result.get("summary", ""))
    st.caption(f"Model: {result.get('model', '-')}" + (" · served from cache" if result.get("cached") else ""))
    for b in result.get("bugs", []):
        st.markdown(f"**Line {b.get('line')}** – {b.get('problem')}  \n➜ {b.get('fix')}")
    if result.get("optimizations"):
        st.markdown("**Optimizations**")
        st.table(result["optimizations"])
    fixed = result.get("fixed_code", "")
    if fixed:
        st.subheader("Suggested code")
        st.code(fixed, language="python")
        st.download_button("Download fixed code", fixed, file_name="fixed.py")
        if bench_call:
            cmp = compare(code, fixed, bench_call)
            if cmp["ok"]:
                st.metric("Speed-up", f"{cmp['speedup']}×",
                          help=f"{cmp['original_ms']:.3f} ms → {cmp['optimized_ms']:.3f} ms per call")
            else:
                st.warning("Benchmark failed; check the benchmark call.")
    if result.get("notes"):
        st.info(result["notes"])
    with st.expander("Raw model response (JSON)"):
        st.json({k: v for k, v in result.items() if k not in ("cached",)})

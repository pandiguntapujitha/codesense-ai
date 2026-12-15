# CodeSense AI

An LLM-powered Python debugging and optimization assistant, built during the Python AI Dev internship at Algonex IT Solutions (June–August 2026).

**Live app:** https://codesense-ai-pujitha.streamlit.app

Paste or upload Python code and CodeSense AI will:

1. **Check it statically** with Python's `ast` module: syntax errors, unused imports, bare `except`, mutable default arguments, `== None`, string concatenation in loops, triple-nested loops.
2. **Run it safely** in a separate process with a timeout and capture any traceback.
3. **Ask an LLM** on Groq (GPT-OSS 120B, falling back to Llama models if needed) for a structured JSON review: bugs, fixes, optimizations with before/after complexity, and corrected code. The prompt uses a role, a few-shot example and the static/runtime findings as context.
4. **Benchmark** the original against the suggested code with `timeit` and show the speed-up.
5. **Scale to whole folders** with a parallel batch mode that writes a CSV report.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then put your Groq API key in .env
# (on Streamlit Community Cloud, add GROQ_API_KEY under App settings → Secrets)
streamlit run app.py
```

Batch mode (static checks only, or add `--llm`):

```bash
python -m core.batch samples
```

Tests:

```bash
pytest -q
```

## Project structure

```
codesense-ai/
├── app.py               Streamlit user interface
├── core/
│   ├── analyzer.py      AST-based static checks
│   ├── runner.py        sandboxed execution + timeit benchmarking
│   ├── prompts.py       system prompt, few-shot example, JSON schema
│   ├── llm_client.py    Groq client, response cache, retry with backoff
│   └── batch.py         parallel folder review -> CSV
├── samples/             buggy example files
├── tests/               pytest tests
├── requirements.txt
└── .env.example
```

## Limitations

- AI suggestions can be wrong. Always read the fixed code and run the tests before using it.
- Code runs in a separate process with a timeout, not a full sandbox. Only run code you trust.
- Do not paste secrets or private code into a hosted LLM.

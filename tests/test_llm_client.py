import httpx
from groq import NotFoundError

import core.llm_client as llm


class _Msg:
    def __init__(self, content):
        self.message = type("M", (), {"content": content})()


class _Resp:
    def __init__(self, content):
        self.choices = [_Msg(content)]
        self.usage = None


def test_falls_back_when_model_not_available(monkeypatch, tmp_path):
    """If the first model is refused (404), the client must try the next one."""
    tried = []

    class FakeCompletions:
        def create(self, model, messages, temperature, **kw):
            tried.append(model)
            if model == "missing-model":
                req = httpx.Request("POST", "https://api.groq.com")
                raise NotFoundError("model_not_found", response=httpx.Response(404, request=req), body=None)
            return _Resp('{"summary": "ok", "bugs": []}')

    class FakeGroq:
        def __init__(self, api_key):
            self.chat = type("C", (), {"completions": FakeCompletions()})()

    monkeypatch.setattr("groq.Groq", FakeGroq)
    monkeypatch.setattr(llm, "MODELS", ["missing-model", "working-model"])
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm, "CACHE_PATH", str(tmp_path / "cache"))

    result = llm.review([{"role": "user", "content": "hi"}], use_cache=False)
    assert tried == ["missing-model", "working-model"]
    assert result["model"] == "working-model" and result["summary"] == "ok"

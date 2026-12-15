"""Groq LLM client with response caching and retry with exponential backoff."""
import hashlib
import json
import os
import shelve
import time

from dotenv import load_dotenv

load_dotenv()
# Tried in order; a model the account can't use is skipped.
MODELS = [m for m in [os.getenv("GROQ_MODEL"), "openai/gpt-oss-120b",
                      "llama-3.3-70b-versatile", "llama-3.1-8b-instant"] if m]
MODEL = MODELS[0]
CACHE_PATH = os.getenv("CODESENSE_CACHE", ".codesense_cache")


def _find_key(d):
    """Search Streamlit secrets (including nested sections) for GROQ_API_KEY."""
    try:
        items = d.items()
    except Exception:
        return None
    for k, v in items:
        if str(k).upper() == "GROQ_API_KEY" and isinstance(v, str):
            return v.strip()
        if not isinstance(v, str):
            found = _find_key(v)
            if found:
                return found
    return None


def get_api_key():
    key = os.getenv("GROQ_API_KEY")
    if key:
        return key.strip()
    try:
        import streamlit as st
        return _find_key(st.secrets)
    except Exception:
        return None


def _key(messages) -> str:
    return hashlib.sha256((MODEL + json.dumps(messages, sort_keys=True)).encode()).hexdigest()


def parse_json(text: str) -> dict:
    """Models sometimes wrap JSON in ``` fences or add text around it; take the outermost object."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model reply")
    return json.loads(text[start:end + 1])


def review(messages, max_retries: int = 4, use_cache: bool = True) -> dict:
    key = _key(messages)
    if use_cache:
        with shelve.open(CACHE_PATH) as db:
            if key in db:
                return {**db[key], "cached": True}

    from groq import Groq, RateLimitError, APIConnectionError
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
    client = Groq(api_key=api_key)

    from groq import NotFoundError, BadRequestError

    def _call(model, json_mode):
        kw = {"response_format": {"type": "json_object"}} if json_mode else {}
        return client.chat.completions.create(model=model, messages=messages, temperature=0.2, **kw)

    last_err = None
    for model in MODELS:
        delay = 1.0
        for attempt in range(max_retries):
            try:
                try:
                    resp = _call(model, True)
                except BadRequestError:
                    resp = _call(model, False)  # model without JSON mode: rely on the prompt
                data = parse_json(resp.choices[0].message.content)
                data["tokens"] = resp.usage.total_tokens if resp.usage else None
                data["model"] = model
                if use_cache:
                    with shelve.open(CACHE_PATH) as db:
                        db[key] = data
                return {**data, "cached": False}
            except NotFoundError as e:  # model not available to this account: try the next one
                last_err = e
                break
            except (RateLimitError, APIConnectionError) as e:
                last_err = e
                if attempt == max_retries - 1:
                    break
                time.sleep(delay)
                delay *= 2
    raise RuntimeError(f"No Groq model could answer: {last_err}")

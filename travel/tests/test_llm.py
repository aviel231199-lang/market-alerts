import asyncio

import httpx

from app import llm


def test_gemini_falls_back_to_next_model_on_quota(monkeypatch):
    seen = []

    def handler(req: httpx.Request):
        if req.url.path.endswith("/models"):
            return httpx.Response(200, json={"models": [
                {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-3.8-flash-lite", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-3.8-flash-image", "supportedGenerationMethods": ["generateContent"]}]})
        seen.append(req.url.path)
        if "flash-lite" not in req.url.path:
            return httpx.Response(429, json={"error": {"message": "quota"}})
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "שלום"}]}}]})

    real = httpx.AsyncClient
    monkeypatch.setattr(llm.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(llm.settings, "gemini_api_key", "k")
    monkeypatch.setattr(llm.settings, "gemini_model", None)
    llm._gemini_model.clear(); llm._exhausted.clear()
    llm.STATUS["pause_until"] = 0
    assert asyncio.run(llm.complete("sys", [{"role": "user", "text": "היי"}])) == "שלום"
    assert llm._gemini_model["name"] == "gemini-3.8-flash-lite"
    assert asyncio.run(llm.complete("sys", [{"role": "user", "text": "היי"}])) == "שלום"
    assert len(seen) == 3  # the exhausted model is skipped the second time

    # all models out of quota: None, and a short pause
    llm._exhausted["gemini-3.8-flash-lite"] = 9e12
    assert asyncio.run(llm.complete("sys", [{"role": "user", "text": "היי"}])) is None
    assert llm.STATUS["pause_until"] > 0
    llm._gemini_model.clear(); llm._exhausted.clear(); llm.STATUS["pause_until"] = 0

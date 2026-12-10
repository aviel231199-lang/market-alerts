"""One small interface over the AI providers: Gemini (free tier) first, then Claude, else None.
Callers fall back to rule-based logic whenever this returns None."""
import json
import logging
from datetime import date

import httpx

from .config import settings

log = logging.getLogger(__name__)
GEMINI = "https://generativelanguage.googleapis.com/v1beta"
_usage = {"day": None, "calls": 0}
_gemini_model: dict = {}


def provider_name() -> str | None:
    if settings.gemini_api_key:
        return "gemini"
    if settings.anthropic_api_key:
        return "claude"
    return None


def _allowed() -> bool:
    """Daily cap on AI calls, so a busy day can't use up the free quota or run up a bill."""
    if not provider_name():
        return False
    today = date.today()
    if _usage["day"] != today:
        _usage["day"], _usage["calls"] = today, 0
    if _usage["calls"] >= settings.ai_daily_limit:
        return False
    _usage["calls"] += 1
    return True


async def _pick_gemini_model(client: httpx.AsyncClient) -> str:
    """Use GEMINI_MODEL if set, else the newest stable Flash model this key can call."""
    if settings.gemini_model:
        return settings.gemini_model
    if "name" in _gemini_model:
        return _gemini_model["name"]
    r = await client.get(f"{GEMINI}/models", params={"pageSize": 200}, headers={"x-goog-api-key": settings.gemini_api_key})
    r.raise_for_status()
    names = [m["name"].removeprefix("models/") for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    bad = ("lite", "image", "tts", "live", "audio", "preview", "exp", "thinking", "embedding", "8b")
    flash = [n for n in names if "flash" in n and not any(b in n for b in bad) and not n.endswith("-latest")]
    flash = flash or [n for n in names if "flash" in n]
    if not flash:
        raise RuntimeError("no Gemini Flash model available for this key")

    def version(n: str) -> tuple:
        nums = [int(x) if x.isdigit() else 0 for x in n.replace("gemini-", "").split("-")[0].split(".")]
        return tuple(nums) + (-len(n),)
    _gemini_model["name"] = max(flash, key=version)
    log.info("Using Gemini model %s", _gemini_model["name"])
    return _gemini_model["name"]


async def _gemini(system: str, messages: list[dict], want_json: bool) -> str:
    contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["text"]}]} for m in messages]
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
            "generationConfig": {"temperature": 0.3, **({"responseMimeType": "application/json"} if want_json else {})}}
    async with httpx.AsyncClient(timeout=40) as client:
        model = await _pick_gemini_model(client)
        r = await client.post(f"{GEMINI}/models/{model}:generateContent", json=body,
                              headers={"x-goog-api-key": settings.gemini_api_key})
        r.raise_for_status()
        cand = r.json()["candidates"][0]
        return "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))


async def _claude(system: str, messages: list[dict], schema: dict | None) -> str:
    import anthropic
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    out = {"effort": "low", **({"format": {"type": "json_schema", "schema": schema}} if schema else {})}
    resp = await client.beta.messages.create(
        model=settings.claude_model, max_tokens=4000, system=system,
        messages=[{"role": m["role"], "content": m["text"]} for m in messages],
        output_config=out, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    if resp.stop_reason not in ("end_turn", "stop_sequence"):
        raise ValueError(f"stop_reason={resp.stop_reason}")
    return "".join(b.text for b in resp.content if b.type == "text")


async def complete(system: str, messages: list[dict], schema: dict | None = None) -> str | None:
    """messages: [{"role": "user"|"assistant", "text": ...}]. With schema, returns a JSON string.
    Returns None when no AI is configured, the daily cap is reached, or the call failed."""
    if not _allowed():
        return None
    try:
        if provider_name() == "gemini":
            if schema:
                system += "\nReply with JSON only, matching this JSON schema:\n" + json.dumps(schema, ensure_ascii=False)
            return await _gemini(system, messages, bool(schema))
        return await _claude(system, messages, schema)
    except Exception as e:
        detail = e.response.text[:300] if isinstance(e, httpx.HTTPStatusError) else ""
        log.warning("AI call failed (%s): %s %s", provider_name(), e, detail)
        return None

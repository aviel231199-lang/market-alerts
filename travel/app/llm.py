"""One small interface over the AI providers: Gemini (free tier) first, then Claude, else None.
Callers fall back to rule-based logic whenever this returns None."""
import json
import logging
import time
from datetime import date

import httpx

from .config import settings

log = logging.getLogger(__name__)
GEMINI = "https://generativelanguage.googleapis.com/v1beta"
_usage = {"day": None, "calls": 0}
_gemini_model: dict = {}
STATUS = {"last_error": None, "pause_until": 0.0}  # last provider error (no secrets), and a short pause after rate limits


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


async def _gemini_models(client: httpx.AsyncClient) -> list[str]:
    """GEMINI_MODEL if set, else this key's stable Flash models, newest first, then the Lite ones.
    Each model has its own free quota, so when one runs out the next one is used."""
    if settings.gemini_model:
        return [settings.gemini_model]
    if "list" in _gemini_model:
        return _gemini_model["list"]
    r = await client.get(f"{GEMINI}/models", params={"pageSize": 200}, headers={"x-goog-api-key": settings.gemini_api_key})
    r.raise_for_status()
    names = [m["name"].removeprefix("models/") for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    bad = ("image", "tts", "live", "audio", "preview", "exp", "thinking", "embedding", "8b")
    flash = [n for n in names if "flash" in n and not any(b in n for b in bad) and not n.endswith("-latest")]
    flash = flash or [n for n in names if "flash" in n]
    if not flash:
        raise RuntimeError("no Gemini Flash model available for this key")

    def version(n: str) -> tuple:
        nums = [int(x) if x.isdigit() else 0 for x in n.replace("gemini-", "").split("-")[0].split(".")]
        return tuple(nums) + (-len(n),)
    full = sorted([n for n in flash if "lite" not in n], key=version, reverse=True)
    lite = sorted([n for n in flash if "lite" in n], key=version, reverse=True)
    _gemini_model["list"] = (full + lite)[:6]
    log.info("Gemini models in order: %s", _gemini_model["list"])
    return _gemini_model["list"]


_exhausted: dict[str, float] = {}  # model -> time its quota may be back


async def _gemini(system: str, messages: list[dict], want_json: bool) -> str:
    contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["text"]}]} for m in messages]
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
            "generationConfig": {"temperature": 0.3, **({"responseMimeType": "application/json"} if want_json else {})}}
    async with httpx.AsyncClient(timeout=25) as client:
        models = [m for m in await _gemini_models(client) if _exhausted.get(m, 0) < time.time()]
        if not models:
            raise httpx.HTTPStatusError("all Gemini models are out of quota", request=None,
                                        response=httpx.Response(429, json={"error": {"message": "all Gemini models are out of quota for now"}}))
        for i, model in enumerate(models):
            r = await client.post(f"{GEMINI}/models/{model}:generateContent", json=body,
                                  headers={"x-goog-api-key": settings.gemini_api_key})
            if r.status_code == 429 and i < len(models) - 1:
                _exhausted[model] = time.time() + 3600  # try this model again in an hour
                log.info("Gemini %s is out of quota, trying %s", model, models[i + 1])
                continue
            r.raise_for_status()
            _gemini_model["name"] = model
            cand = r.json()["candidates"][0]
            return "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
    raise RuntimeError("unreachable")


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
    if time.time() < STATUS["pause_until"] or not _allowed():
        return None
    try:
        if provider_name() == "gemini":
            if schema:
                system += "\nReply with JSON only, matching this JSON schema:\n" + json.dumps(schema, ensure_ascii=False)
            return await _gemini(system, messages, bool(schema))
        return await _claude(system, messages, schema)
    except Exception as e:
        status = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else None
        detail = ""
        if status:
            try:
                detail = (e.response.json().get("error") or {}).get("message", "")[:700]
            except Exception:
                detail = e.response.text[:700]
        STATUS["last_error"] = f"{status or type(e).__name__}: {detail or str(e)[:200]}"
        if status == 429:  # every model is rate limited or out of quota: stop trying for a while
            STATUS["pause_until"] = time.time() + 300
        log.warning("AI call failed (%s): %s", provider_name(), STATUS["last_error"])
        return None

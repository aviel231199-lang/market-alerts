"""Destination photos from Wikipedia, fetched by our server and cached, so the visitor's browser
only talks to our site (Wikimedia asks automated clients for a User-Agent and limits thumbnail sizes)."""
import re

import httpx

from .airports import AIRPORTS

UA = {"User-Agent": "TravelDealsSite/1.0 (small non-commercial trip search site)"}
_CACHE: dict[str, tuple[bytes, str] | None] = {}
_MAX = 300


async def _summary(c: httpx.AsyncClient, lang: str, title: str) -> str:
    r = await c.get(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}")
    if r.status_code != 200:
        return ""
    src = (r.json().get("thumbnail") or {}).get("source", "")
    return "" if ".svg" in src.lower() else src


async def photo(code: str, name: str) -> tuple[bytes, str] | None:
    key = code or name
    if key in _CACHE:
        return _CACHE[key]
    city = AIRPORTS.get(code, {}).get("city")
    out = None
    async with httpx.AsyncClient(timeout=12, headers=UA, follow_redirects=True) as c:
        tries = ([("en", city)] if city else []) + ([("he", name.split("(")[0].strip())] if name else [])
        for lang, title in tries:
            try:
                src = await _summary(c, lang, title.replace(" ", "_"))
                if not src:
                    continue
                # a bigger standard size first, then the size Wikipedia offered
                for url in dict.fromkeys([re.sub(r"/\d+px-", "/960px-", src), src]):
                    r = await c.get(url)
                    if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                        out = (r.content, r.headers["content-type"])
                        break
                if out:
                    break
            except httpx.HTTPError:
                return None  # network trouble: don't remember the miss
    if len(_CACHE) >= _MAX:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = out
    return out

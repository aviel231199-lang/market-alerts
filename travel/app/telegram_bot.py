"""Minimal Telegram bot over the Bot API (long polling, no extra dependency).
Commands: /start, /deals, /search <free text>, /alerts, /watch <free text>"""
import asyncio
import logging

import httpx

from .config import settings

log = logging.getLogger(__name__)


def _url(method: str) -> str:
    return f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"


async def send(chat_id: str | int | None, text: str) -> bool:
    chat_id = chat_id or settings.telegram_default_chat_id
    if not (settings.telegram_bot_token and chat_id):
        log.info("[telegram disabled] %s", text.replace("\n", " | "))
        return False
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post(_url("sendMessage"), json={"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True})
        return r.status_code == 200


async def poll(handler) -> None:
    """handler(chat_id, text) -> reply text (awaitable)."""
    if not settings.telegram_bot_token:
        return
    offset = 0
    async with httpx.AsyncClient(timeout=70) as c:
        while True:
            try:
                r = await c.get(_url("getUpdates"), params={"timeout": 50, "offset": offset})
                for u in r.json().get("result", []):
                    offset = u["update_id"] + 1
                    msg = u.get("message") or {}
                    if "text" in msg:
                        reply = await handler(str(msg["chat"]["id"]), msg["text"])
                        if reply:
                            await send(msg["chat"]["id"], reply)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.warning("telegram poll error: %s", e)
                await asyncio.sleep(5)

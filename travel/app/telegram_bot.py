"""Minimal Telegram bot over the Bot API (long polling, no extra dependency).
Commands: /start, /deals, /search <free text>, /alerts, /watch <free text>, /stop <id>.
Any other text goes to the same AI agent as the site's chat."""
import asyncio
import logging

import httpx

from .config import settings

log = logging.getLogger(__name__)
BOT = {"username": None}
COMMANDS = [("deals", "הדילים הכי זולים עכשיו"), ("lastminute", "טיסות רגע אחרון"), ("search", "חיפוש בטקסט חופשי"), ("watch", "התראה כשהמחיר יורד"),
            ("alerts", "ההתראות שלי"), ("help", "עזרה")]


def _url(method: str) -> str:
    return f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"


async def send(chat_id: str | int | None, text: str, buttons: list[tuple[str, str]] | None = None) -> bool:
    chat_id = chat_id or settings.telegram_default_chat_id
    if not (settings.telegram_bot_token and chat_id):
        log.info("[telegram disabled] %s", text.replace("\n", " | "))
        return False
    body = {"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True}
    if buttons:
        body["reply_markup"] = {"inline_keyboard": [[{"text": t, "url": u}] for t, u in buttons]}
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post(_url("sendMessage"), json=body)
        return r.status_code == 200


async def typing(chat_id: str | int) -> None:
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            await c.post(_url("sendChatAction"), json={"chat_id": chat_id, "action": "typing"})
    except Exception:
        pass


async def setup() -> str | None:
    """Learn the bot's @username (for t.me links) and register the command menu."""
    if not settings.telegram_bot_token:
        return None
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            body = (await c.get(_url("getMe"))).json()
            if not body.get("ok"):
                log.warning("telegram getMe failed: %s %s", body.get("error_code"), body.get("description"))
                return None
            BOT["username"] = (body.get("result") or {}).get("username")
            await c.post(_url("setMyCommands"), json={"commands": [{"command": k, "description": d} for k, d in COMMANDS]})
    except Exception as e:
        log.warning("telegram setup failed: %s", e)
    return BOT["username"]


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
                        chat_id = msg["chat"]["id"]
                        await typing(chat_id)
                        reply = await handler(str(chat_id), msg["text"])
                        if isinstance(reply, tuple):
                            await send(chat_id, *reply)
                        elif reply:
                            await send(chat_id, reply)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.warning("telegram poll error: %s", e)
                await asyncio.sleep(5)

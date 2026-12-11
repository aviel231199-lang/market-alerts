import hashlib
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path

import os
import re
import secrets
import time

from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

from . import ai, guides, lastminute, llm, photos, places_i18n, telegram_bot
from .airports import AIRPORTS, REGION_HE, REGIONS, name_he
from .alerts import check_alert, format_trip
from .config import settings
from .learning import dislike_airline, learn_from_choice
from .models import AlertRule, SearchQuery, Trip
from .packages import build_packages
from .providers.base import FlightProvider
from .providers.google_flights import GoogleFlights, GoogleHotels
from .providers.kiwi import KiwiProvider
from .providers.kiwi_mcp import KiwiMcpProvider
from .providers.multi import MultiProvider
from .providers.mock import MockProvider
from .providers.travelpayouts import TravelpayoutsProvider
from .search import DEFAULT_PREFS, dedupe, rank, search
from .storage import Store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("travel")
STATIC = Path(__file__).parent / "static"

def make_provider() -> FlightProvider:
    sources: list[FlightProvider] = []
    if settings.travelpayouts_token:
        sources.append(TravelpayoutsProvider(settings.travelpayouts_token, settings.travelpayouts_marker, settings.currency))
    elif settings.kiwi_api_key:
        sources.append(KiwiProvider(settings.kiwi_api_key, settings.currency))
    if settings.kiwi_live:
        sources.append(KiwiMcpProvider(settings.currency))
    if not sources:
        return MockProvider()
    return sources[0] if len(sources) == 1 else MultiProvider(sources)


provider: FlightProvider = make_provider()
live = GoogleFlights(settings.serpapi_key, settings.currency, settings.google_flights_daily_limit) if settings.serpapi_key else None
KIWI = next((p for p in getattr(provider, "providers", [provider]) if isinstance(p, KiwiMcpProvider)), None)


def kiwi_calls(q: SearchQuery) -> list[dict]:
    return KIWI.browser_calls(q) if KIWI else []


live_hotels = GoogleHotels(settings.serpapi_key, settings.currency) if settings.serpapi_key else None
store = Store()


def prefs(user_id: int | None = None) -> dict:
    return {**DEFAULT_PREFS, **store.prefs(user_id)}


async def run_alerts() -> list[dict]:
    fired = []
    for rule in store.alerts(active_only=True):
        try:
            hit = await check_alert(provider, store, rule, prefs(rule.user_id))
        except Exception as e:
            log.warning("alert %s failed: %s", rule.id, e)
            continue
        if hit:
            trip, reason = hit
            owner = store.user(rule.user_id) if rule.user_id else None
            chat = rule.chat_id or (owner or {}).get("telegram_chat_id")
            await telegram_bot.send(chat, f"🔔 {rule.name}\n" + format_trip(trip, reason))
            fired.append({"alert": rule.name, "reason": reason, "trip": trip.model_dump(mode="json")})
    return fired


async def _alert_loop():
    while True:
        await run_alerts()
        try:
            await push_lastminute()
        except Exception as e:
            log.warning("last-minute push failed: %s", e)
        await asyncio.sleep(settings.alert_interval_min * 60)


HELP = ("אני סוכן החופשות שלך 🌍 פשוט כתבו לי כמו לחבר, למשל:\n"
        "• \"סופ\"ש ביוון בפברואר עד 600 שקל\"\n"
        "• \"מה כדאי לדעת על כבודה בלואו קוסט?\"\n\n"
        "פקודות:\n"
        "/deals — הדילים הכי זולים מתל אביב ב-60 הימים הקרובים\n"
        "/lastminute — טיסות רגע אחרון בשבועיים הקרובים | /lastminute on — התראה על כל ירידת מחיר גדולה\n"
        "/watch <טקסט חופשי> — אעקוב ואשלח התראה כשהמחיר יורד\n"
        "/alerts — ההתראות שלך | /stop <מספר> — ביטול התראה")
LINK_CODES: dict[str, tuple[int, float]] = {}   # one-time codes that link a Telegram chat to a site account
BOT_CHATS: dict[str, list[dict]] = {}          # short conversation memory per Telegram chat


def _site_button() -> list[tuple[str, str]]:
    domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
    url = settings.public_url or (f"https://{domain}" if domain else "")
    return [("🌍 לפתוח את האתר", url)] if url else []


async def bot_handler(chat_id: str, text: str):
    cmd, _, arg = text.strip().partition(" ")
    cmd = cmd.split("@")[0].lower()
    if cmd == "/lastminute" or (cmd == "/start" and arg.strip() == "lm"):
        subs = store.kv_get("lm_subs", [])
        if arg.strip() in ("on", "lm"):
            if chat_id not in subs:
                store.kv_set("lm_subs", subs + [chat_id])
            return ("✅ נרשמת לדילים של רגע אחרון! כשמחיר טיסה בשבועיים הקרובים יורד "
                    f"ב-{lastminute.DROP_ALERT_PCT}% ומעלה מהמחיר הרגיל, אשלח לך הודעה.\nלביטול: /lastminute off")
        if arg.strip() == "off":
            store.kv_set("lm_subs", [c for c in subs if c != chat_id])
            return "🔕 ביטלתי את ההתראות של רגע אחרון."
        items = await lastminute_lines(5)
        if not items:
            return "לא מצאתי עכשיו טיסות רגע אחרון. נסו שוב מאוחר יותר."
        tail = "" if chat_id in subs else "\n\n🔔 רוצים הודעה על כל ירידת מחיר גדולה? כתבו /lastminute on"
        return "⚡ רגע אחרון: הטיסות הכי זולות בשבועיים הקרובים\n\n" + lastminute_text(items) + tail
    if cmd == "/start" and arg:
        uid, exp = LINK_CODES.pop(arg.strip(), (None, 0))
        if uid and exp > time.time():
            store.set_user_chat(uid, chat_id)
            u = store.user(uid)
            return (f"✅ החשבון {u['username']} חובר לטלגרם!\nמעכשיו ההתראות שלך מהאתר יגיעו לכאן.\n\n" + HELP, _site_button())
        return "הקישור הזה כבר לא בתוקף. לחצו שוב על \"חיבור לטלגרם\" באתר.\n\n" + HELP
    if cmd in ("/start", "/help"):
        return ("שלום! 👋\n" + HELP, _site_button())
    if cmd == "/deals":
        trips = await deals_trips(60, None)
        return "🔥 הדילים הכי זולים עכשיו:\n\n" + "\n\n".join(format_trip(t) for t in trips[:5])
    if cmd == "/watch" and arg:
        q = await ai.parse_text(arg)
        owner = store.user_by_chat(chat_id)
        a = store.add_alert(AlertRule(name=arg[:60], query=q, target_price=q.max_price, chat_id=chat_id),
                            owner["id"] if owner else None)
        return f"✅ התראה #{a.id} נשמרה. אבדוק כל {settings.alert_interval_min // 60} שעות ואעדכן כשיש דיל."
    if cmd == "/alerts":
        mine = [a for a in store.alerts() if a.chat_id == chat_id]
        return "\n".join(f"#{a.id} {a.name}" for a in mine) or "אין לך התראות פעילות. כתבו /watch ואחריו מה לחפש."
    if cmd == "/stop" and arg.isdigit():
        if any(a.id == int(arg) and a.chat_id == chat_id for a in store.alerts()):
            store.delete_alert(int(arg))
            return "🗑️ ההתראה בוטלה."
        return "לא נמצאה התראה כזו."
    if cmd == "/search" and not arg:
        return "כתבו מה לחפש, למשל: /search רומא במאי עד 800"
    if cmd.startswith("/") and cmd != "/search":
        return HELP
    # Free text (or /search): the same agent as the site's chat, with a short memory
    msg = arg if cmd == "/search" else text
    history = BOT_CHATS.setdefault(chat_id, [])
    history.append({"role": "user", "text": msg})
    turn = await ai.chat(history[-12:])
    if turn["search_request"]:
        q = await ai.parse_text(turn["search_request"])
        q.limit = 5
        owner = store.user_by_chat(chat_id)
        trips = (await search(provider, q, prefs(owner["id"] if owner else None), live))[:3]
        reply = await ai.recommend(trips, turn["search_request"]) if trips else \
            "לא מצאתי טיסות שמתאימות. נסו תאריכים גמישים יותר, יעד רחב יותר או תקציב גבוה יותר."
        if trips:
            reply += "\n\n" + "\n\n".join(format_trip(t) for t in trips)
    else:
        reply = turn["reply"]
    history.append({"role": "assistant", "text": reply[:1500]})
    del history[:-12]
    return reply


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(_alert_loop())]
    if settings.telegram_bot_token:
        await telegram_bot.setup()
        tasks.append(asyncio.create_task(telegram_bot.poll(bot_handler)))
    log.info("provider=%s claude=%s telegram=%s", provider.name, bool(settings.anthropic_api_key), bool(settings.telegram_bot_token))
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="Budget Travel Agent", lifespan=lifespan)


app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.add_middleware(GZipMiddleware, minimum_size=1024)


def _asset_version() -> str:
    h = hashlib.sha1()
    for name in ("site.js", "site.css", "i18n.js", "i18n-dict.js", "theme.css", "worldmap.js", "world.json", "bg.js", "img/earth-map.webp", "img/clouds.webp"):
        h.update((STATIC / name).read_bytes())
    return h.hexdigest()[:10]


ASSET_V = _asset_version()


def _page(name: str) -> HTMLResponse:
    """Serve an HTML page with versioned asset links, so phones never keep an old site.js/site.css."""
    html = (STATIC / name).read_text(encoding="utf-8")
    html = html.replace('/static/site.js"', f'/static/site.js?v={ASSET_V}"').replace('/static/site.css"', f'/static/site.css?v={ASSET_V}"')
    for asset in ("i18n.js", "i18n-dict.js", "theme.css", "worldmap.js", "world.json", "bg.js"):
        html = html.replace(f'/static/{asset}"', f'/static/{asset}?v={ASSET_V}"')
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/")
async def index():
    return _page("index.html")


@app.get("/manifest.webmanifest")
async def manifest():
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
async def service_worker():
    return FileResponse(STATIC / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/api/photo")
async def api_photo(code: str = "", name: str = ""):
    got = await photos.photo(code.upper()[:3], name[:60])
    if not got:
        return Response(status_code=404, headers={"Cache-Control": "public, max-age=86400"})
    return Response(got[0], media_type=got[1], headers={"Cache-Control": "public, max-age=2592000"})


@app.get("/guides")
async def guides_index():
    return HTMLResponse(guides.index_page(ASSET_V), headers={"Cache-Control": "no-cache"})


@app.get("/guide/{slug}")
async def guide(slug: str):
    html = guides.guide_page(slug, ASSET_V)
    if not html:
        raise HTTPException(404, "אין מדריך כזה")
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/api/guide-flights")
async def guide_flights(code: str):
    t = date.today()
    q = SearchQuery(destination=[code.upper()[:3]], date_from=t + timedelta(days=3), date_to=t + timedelta(days=75),
                    nights_min=3, nights_max=7, sort="cheapest", limit=4)
    return {"trips": await search(provider, q, prefs())}


@app.get("/privacy")
async def privacy_page():
    return _page("privacy.html")


@app.get("/terms")
async def terms_page():
    return _page("terms.html")


@app.get("/accessibility")
async def accessibility_page():
    return _page("accessibility.html")


@app.get("/api/meta")
async def meta():
    return {"provider": provider.name, "ai": llm.provider_name(), "telegram": bool(settings.telegram_bot_token),
            "telegram_bot": telegram_bot.BOT["username"], "google_flights": bool(live),
            "ai_model": llm._gemini_model.get("name"), "ai_error": llm.STATUS["last_error"],
            "sources": getattr(provider, "status", None),
            "contact_email": settings.contact_email,
            "guides": {g["code"]: s for s, g in guides.GUIDES.items()},
            "places_i18n": places_i18n.hebrew_map(),
            "airports": {k: v["he"] for k, v in AIRPORTS.items()}, "regions": REGION_HE, "region_codes": REGIONS}


# ---- accounts (simple username + password; the session lives in an http-only cookie)
SESSION_COOKIE = "session"
USERNAME_RE = re.compile(r"^[\w\u0590-\u05FF .@+\-]{2,40}$")


def current_user(session: str | None) -> dict | None:
    return store.session_user(session)


def uid(session: str | None) -> int | None:
    u = current_user(session)
    return u["id"] if u else None


class Credentials(BaseModel):
    username: str
    password: str


def _login_response(response: Response, user: dict) -> dict:
    token = store.new_session(user["id"])
    response.set_cookie(SESSION_COOKIE, token, max_age=60 * 60 * 24 * 365, httponly=True, samesite="lax", secure=True)
    return user


@app.post("/api/auth/register")
async def register(body: Credentials, response: Response):
    name = " ".join(body.username.split())
    if not USERNAME_RE.match(name):
        raise HTTPException(400, "שם משתמש: 2 עד 40 תווים (אותיות, מספרים, רווח, נקודה, מקף או @)")
    if len(body.password) < 4:
        raise HTTPException(400, "הסיסמה צריכה להיות באורך 4 תווים לפחות")
    user = store.create_user(name, body.password)
    if not user:
        raise HTTPException(409, "שם המשתמש הזה כבר תפוס")
    return _login_response(response, user)


@app.post("/api/auth/login")
async def login(body: Credentials, response: Response):
    user = store.check_login(" ".join(body.username.split()), body.password)
    if not user:
        raise HTTPException(401, "שם משתמש או סיסמה לא נכונים")
    return _login_response(response, user)


@app.post("/api/auth/logout")
async def logout(response: Response, session: str | None = Cookie(None)):
    if session:
        store.end_session(session)
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@app.get("/api/auth/me")
async def me(session: str | None = Cookie(None)):
    return {"user": current_user(session)}


class ChatIdBody(BaseModel):
    chat_id: str | None = None


@app.post("/api/auth/telegram-link")
async def telegram_link(session: str | None = Cookie(None)):
    """One-time t.me link: opening it in Telegram connects that chat to this account."""
    u = _need_user(session)
    if not telegram_bot.BOT["username"]:
        raise HTTPException(503, "הבוט בטלגרם עוד לא מחובר")
    now = time.time()
    for k in [k for k, (_, exp) in LINK_CODES.items() if exp < now]:
        LINK_CODES.pop(k, None)
    code = secrets.token_urlsafe(12)
    LINK_CODES[code] = (u["id"], now + 600)
    return {"url": f"https://t.me/{telegram_bot.BOT['username']}?start={code}"}


@app.post("/api/auth/telegram")
async def set_telegram(body: ChatIdBody, session: str | None = Cookie(None)):
    u = current_user(session)
    if not u:
        raise HTTPException(401, "צריך להתחבר")
    store.set_user_chat(u["id"], (body.chat_id or "").strip() or None)
    return store.user(u["id"])


# ---- the chat agent
class ChatBody(BaseModel):
    messages: list[dict]


def site_lang(lang: str | None) -> str:
    """The language the visitor picked on the site (a cookie the page sets)."""
    return lang if lang in ("en", "ru") else "he"


NO_TRIPS = {"he": "לא מצאתי טיסות שמתאימות לבקשה הזו. נסו תאריכים גמישים יותר, יעד רחב יותר או תקציב גבוה יותר.",
            "en": "I couldn't find flights for this request. Try more flexible dates, a wider destination or a higher budget.",
            "ru": "Не нашёл подходящих рейсов. Попробуйте более гибкие даты, другое направление или больший бюджет."}


@app.post("/api/chat")
async def api_chat(body: ChatBody, session: str | None = Cookie(None), lang: str | None = Cookie(None)):
    lang = site_lang(lang)
    turn = await ai.chat(body.messages, lang)
    if not turn["search_request"]:
        return {"reply": turn["reply"], "trips": [], "query": None, "ai": turn["ai"]}
    q = await ai.parse_text(turn["search_request"])
    trips = (await search(provider, q, prefs(uid(session)), live))[:4]
    rec = await ai.recommend(trips, turn["search_request"], lang) if trips else NO_TRIPS[lang]
    return {"reply": rec, "trips": trips, "query": q, "ai": turn["ai"]}


@app.post("/api/search")
async def api_search(q: SearchQuery, session: str | None = Cookie(None), lang: str | None = Cookie(None)):
    trips = await search(provider, q, prefs(uid(session)), live)
    return {"trips": trips, "recommendation": ai.template_recommendation(trips, site_lang(lang)), "query": q, "kiwi": kiwi_calls(q)}


class Ask(BaseModel):
    text: str


@app.post("/api/ask")
async def api_ask(body: Ask, session: str | None = Cookie(None), lang: str | None = Cookie(None)):
    q = await ai.parse_text(body.text)
    trips = await search(provider, q, prefs(uid(session)), live)
    return {"query": q, "trips": trips, "recommendation": await ai.recommend(trips, body.text, site_lang(lang)), "kiwi": kiwi_calls(q)}


def deals_query(days: int, max_price: float | None, weekends: bool = False) -> SearchQuery:
    return SearchQuery(destination=["anywhere"], date_from=date.today() + timedelta(days=2),
                       date_to=date.today() + timedelta(days=days), nights_min=2 if weekends else 3,
                       nights_max=3 if weekends else 6, weekends_only=weekends, max_price=max_price, sort="cheapest", limit=60)


def one_per_destination(trips: list[Trip], cap: int = 20) -> list[Trip]:
    best: dict[str, Trip] = {}
    for t in trips:  # already sorted cheapest first
        best.setdefault(t.destination, t)
    return list(best.values())[:cap]


async def deals_trips(days: int, max_price: float | None, weekends: bool = False) -> list[Trip]:
    return one_per_destination(await search(provider, deals_query(days, max_price, weekends), prefs()))


@app.get("/api/deals")
async def api_deals(days: int = 60, max_price: float | None = None, weekends: bool = False):
    q = deals_query(min(days, 120), max_price, weekends)
    return {"trips": one_per_destination(await search(provider, q, prefs())), "query": q, "kiwi": kiwi_calls(q)}


@app.get("/api/lastminute")
async def api_lastminute(days: int = 14, max_price: float | None = None):
    q, trips, usual = await lastminute.last_minute(provider, prefs(), min(max(days, 2), 21), max_price)
    return {"trips": one_per_destination(trips), "usual": usual, "query": q, "kiwi": kiwi_calls(q)}


async def lastminute_lines(limit: int = 5, only_drops: bool = False) -> list[tuple[Trip, int]]:
    _, trips, usual = await lastminute.last_minute(provider, prefs(), 14)
    out = [(t, lastminute.drop_pct(t, usual)) for t in one_per_destination(trips, 40)]
    if only_drops:
        out = sorted((x for x in out if x[1] >= lastminute.DROP_ALERT_PCT), key=lambda x: -x[1])
    return out[:limit]


def lastminute_text(items: list[tuple[Trip, int]]) -> str:
    return "\n\n".join((f"⬇️ {d}% מתחת למחיר הרגיל\n" if d >= 10 else "") + format_trip(t) for t, d in items)


async def push_lastminute() -> int:
    """Send new big last-minute drops to the Telegram chats that asked for them."""
    subs = store.kv_get("lm_subs", [])
    if not subs or not settings.telegram_bot_token:
        return 0
    sent = store.kv_get("lm_sent", [])
    new = [(t, d) for t, d in await lastminute_lines(10, only_drops=True) if lastminute.key(t) not in sent][:3]
    if not new:
        return 0
    for chat in subs:
        await telegram_bot.send(chat, "⚡ דיל רגע אחרון!\n\n" + lastminute_text(new))
    store.kv_set("lm_sent", (sent + [lastminute.key(t) for t, _ in new])[-300:])
    return len(new)


class KiwiMerge(BaseModel):
    query: SearchQuery
    trips: list[Trip] = []
    itineraries: list[dict] = []
    deals: bool = False


@app.post("/api/kiwi/merge")
async def kiwi_merge(body: KiwiMerge, session: str | None = Cookie(None)):
    """Live Kiwi.com results fetched by the visitor's browser, merged into the results it already shows."""
    if not KIWI:
        return {"trips": body.trips, "added": 0}
    found = KIWI.parse(body.itineraries, body.query)
    merged = dedupe(body.trips + found)
    q = body.query.model_copy(update={"limit": max(body.query.limit, len(body.trips))})
    ranked = rank(merged, q, prefs(uid(session)))
    if body.deals:
        ranked = one_per_destination(ranked)
    have = {id(t) for t in found}
    return {"trips": ranked, "added": sum(1 for t in ranked if id(t) in have)}


class PackageReq(BaseModel):
    trip: Trip
    adults: int = 2
    trip_adults: int = 1


@app.post("/api/packages")
async def api_packages(body: PackageReq):
    t = body.trip
    hotels = None
    if live_hotels:
        check_in = t.outbound.segments[-1].arrive.date()
        check_out = t.inbound.segments[0].depart.date() if t.inbound else check_in + timedelta(days=t.nights or 3)
        city = AIRPORTS.get(t.destination, {}).get("city") or t.destination_name
        found = await live_hotels.hotels(city, name_he(t.destination), check_in, check_out, body.adults)
        hotels = found if len(found) >= 2 else None
    return {"packages": build_packages(t, body.adults, body.trip_adults, hotels)}


def _need_user(session: str | None) -> dict:
    u = current_user(session)
    if not u:
        raise HTTPException(401, "כדי לשמור התראות צריך להתחבר")
    return u


@app.get("/api/alerts")
async def list_alerts(session: str | None = Cookie(None)):
    u = current_user(session)
    return store.alerts(user_id=u["id"]) if u else []


@app.post("/api/alerts")
async def add_alert(a: AlertRule, session: str | None = Cookie(None)):
    u = _need_user(session)
    return store.add_alert(a.model_copy(update={"chat_id": a.chat_id or u["telegram_chat_id"], "user_id": u["id"]}), u["id"])


class AskAlert(BaseModel):
    text: str
    chat_id: str | None = None


@app.post("/api/alerts/from-text")
async def add_alert_text(body: AskAlert, session: str | None = Cookie(None)):
    u = _need_user(session)
    q = await ai.parse_text(body.text)
    return store.add_alert(AlertRule(name=body.text[:60], query=q, target_price=q.max_price,
                                     chat_id=body.chat_id or u["telegram_chat_id"]), u["id"])


@app.delete("/api/alerts/{alert_id}")
async def del_alert(alert_id: int, session: str | None = Cookie(None)):
    u = _need_user(session)
    store.delete_alert(alert_id, u["id"])
    return {"ok": True}


@app.post("/api/alerts/check")
async def check_now():
    return {"fired": await run_alerts()}


@app.get("/api/history")
async def history(route: str):
    return {"route": route, "median": store.median_price(route, 1), "points": store.history(route)}


@app.get("/api/prefs")
async def get_prefs(session: str | None = Cookie(None)):
    return prefs(uid(session))


class Feedback(BaseModel):
    chosen: dict
    alternatives: list[dict]


@app.post("/api/feedback")
async def feedback(body: Feedback, session: str | None = Cookie(None)):
    return learn_from_choice(store, body.chosen, body.alternatives, uid(session))


@app.post("/api/prefs/dislike/{airline}")
async def dislike(airline: str, session: str | None = Cookie(None)):
    if not airline.isalnum() or len(airline) > 3:
        raise HTTPException(400, "airline code expected")
    return {"disliked_airlines": dislike_airline(store, airline, uid(session))}


@app.get("/health")
async def health():
    return {"ok": True, "db": "postgres" if store.pg else "sqlite"}

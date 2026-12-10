import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai, telegram_bot
from .airports import AIRPORTS, REGION_HE, REGIONS
from .alerts import check_alert, format_trip
from .config import settings
from .learning import dislike_airline, learn_from_choice
from .models import AlertRule, SearchQuery, Trip
from .packages import build_packages
from .providers.base import FlightProvider
from .providers.kiwi import KiwiProvider
from .providers.mock import MockProvider
from .providers.travelpayouts import TravelpayoutsProvider
from .search import DEFAULT_PREFS, search
from .storage import Store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("travel")
STATIC = Path(__file__).parent / "static"

def make_provider() -> FlightProvider:
    if settings.travelpayouts_token:
        return TravelpayoutsProvider(settings.travelpayouts_token, settings.travelpayouts_marker, settings.currency)
    if settings.kiwi_api_key:
        return KiwiProvider(settings.kiwi_api_key, settings.currency)
    return MockProvider()


provider: FlightProvider = make_provider()
store = Store()


def prefs() -> dict:
    return {**DEFAULT_PREFS, **store.prefs()}


async def run_alerts() -> list[dict]:
    fired = []
    for rule in store.alerts(active_only=True):
        try:
            hit = await check_alert(provider, store, rule, prefs())
        except Exception as e:
            log.warning("alert %s failed: %s", rule.id, e)
            continue
        if hit:
            trip, reason = hit
            await telegram_bot.send(rule.chat_id, f"🔔 {rule.name}\n" + format_trip(trip, reason))
            fired.append({"alert": rule.name, "reason": reason, "trip": trip.model_dump(mode="json")})
    return fired


async def _alert_loop():
    while True:
        await run_alerts()
        await asyncio.sleep(settings.alert_interval_min * 60)


HELP = ("שלום! אני סוכן החופשות שלך 🌍\n"
        "/deals — הדילים הכי זולים מתל אביב ב-60 הימים הקרובים\n"
        "/search <טקסט חופשי> — למשל: /search סופ\"ש ביוון בנובמבר עד 800\n"
        "/watch <טקסט חופשי> — מעקב והתראה כשהמחיר יורד\n"
        "/alerts — ההתראות שלך | /stop <מספר> — ביטול התראה")


async def bot_handler(chat_id: str, text: str) -> str:
    cmd, _, arg = text.strip().partition(" ")
    cmd = cmd.split("@")[0].lower()
    if cmd in ("/start", "/help"):
        return HELP + f"\n\nה-chat id שלך: {chat_id}"
    if cmd == "/deals":
        trips = await deals_trips(60, None)
        return "🔥 הדילים הכי זולים עכשיו:\n\n" + "\n\n".join(format_trip(t) for t in trips[:5])
    if cmd == "/search" or not cmd.startswith("/"):
        q = await ai.parse_text(arg if cmd == "/search" else text)
        q.limit = 5
        trips = await search(provider, q, prefs())
        rec = await ai.recommend(trips, arg or text)
        return rec + "\n\n" + "\n\n".join(format_trip(t) for t in trips[:5]) if trips else rec
    if cmd == "/watch" and arg:
        q = await ai.parse_text(arg)
        a = store.add_alert(AlertRule(name=arg[:60], query=q, target_price=q.max_price, chat_id=chat_id))
        return f"✅ התראה #{a.id} נשמרה. אבדוק כל {settings.alert_interval_min // 60} שעות ואעדכן כשיש דיל."
    if cmd == "/alerts":
        mine = [a for a in store.alerts() if a.chat_id == chat_id]
        return "\n".join(f"#{a.id} {a.name}" for a in mine) or "אין לך התראות פעילות."
    if cmd == "/stop" and arg.isdigit():
        if any(a.id == int(arg) and a.chat_id == chat_id for a in store.alerts()):
            store.delete_alert(int(arg))
            return "🗑️ ההתראה בוטלה."
        return "לא נמצאה התראה כזו."
    return HELP


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(_alert_loop())]
    if settings.telegram_bot_token:
        tasks.append(asyncio.create_task(telegram_bot.poll(bot_handler)))
    log.info("provider=%s claude=%s telegram=%s", provider.name, bool(settings.anthropic_api_key), bool(settings.telegram_bot_token))
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="Budget Travel Agent", lifespan=lifespan)


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/privacy")
async def privacy_page():
    return FileResponse(STATIC / "privacy.html")


@app.get("/terms")
async def terms_page():
    return FileResponse(STATIC / "terms.html")


@app.get("/accessibility")
async def accessibility_page():
    return FileResponse(STATIC / "accessibility.html")


@app.get("/api/meta")
async def meta():
    return {"provider": provider.name, "ai": bool(settings.anthropic_api_key), "telegram": bool(settings.telegram_bot_token),
            "contact_email": settings.contact_email,
            "airports": {k: v["he"] for k, v in AIRPORTS.items()}, "regions": REGION_HE, "region_codes": REGIONS}


@app.post("/api/search")
async def api_search(q: SearchQuery):
    trips = await search(provider, q, prefs())
    return {"trips": trips, "recommendation": ai.template_recommendation(trips)}


class Ask(BaseModel):
    text: str


@app.post("/api/ask")
async def api_ask(body: Ask):
    q = await ai.parse_text(body.text)
    trips = await search(provider, q, prefs())
    return {"query": q, "trips": trips, "recommendation": await ai.recommend(trips, body.text)}


async def deals_trips(days: int, max_price: float | None, weekends: bool = False) -> list[Trip]:
    q = SearchQuery(destination=["anywhere"], date_from=date.today() + timedelta(days=2),
                    date_to=date.today() + timedelta(days=days), nights_min=2 if weekends else 3,
                    nights_max=3 if weekends else 6, weekends_only=weekends, max_price=max_price, sort="cheapest", limit=60)
    trips = await search(provider, q, prefs())
    best: dict[str, Trip] = {}
    for t in trips:  # one deal per destination
        best.setdefault(t.destination, t)
    return list(best.values())[:20]


@app.get("/api/deals")
async def api_deals(days: int = 60, max_price: float | None = None, weekends: bool = False):
    return {"trips": await deals_trips(min(days, 120), max_price, weekends)}


class PackageReq(BaseModel):
    trip: Trip
    adults: int = 2
    trip_adults: int = 1


@app.post("/api/packages")
async def api_packages(body: PackageReq):
    return {"packages": build_packages(body.trip, body.adults, body.trip_adults)}


@app.get("/api/alerts")
async def list_alerts():
    return store.alerts()


@app.post("/api/alerts")
async def add_alert(a: AlertRule):
    return store.add_alert(a)


class AskAlert(BaseModel):
    text: str
    chat_id: str | None = None


@app.post("/api/alerts/from-text")
async def add_alert_text(body: AskAlert):
    q = await ai.parse_text(body.text)
    return store.add_alert(AlertRule(name=body.text[:60], query=q, target_price=q.max_price, chat_id=body.chat_id))


@app.delete("/api/alerts/{alert_id}")
async def del_alert(alert_id: int):
    store.delete_alert(alert_id)
    return {"ok": True}


@app.post("/api/alerts/check")
async def check_now():
    return {"fired": await run_alerts()}


@app.get("/api/history")
async def history(route: str):
    return {"route": route, "median": store.median_price(route, 1), "points": store.history(route)}


@app.get("/api/prefs")
async def get_prefs():
    return prefs()


class Feedback(BaseModel):
    chosen: dict
    alternatives: list[dict]


@app.post("/api/feedback")
async def feedback(body: Feedback):
    return learn_from_choice(store, body.chosen, body.alternatives)


@app.post("/api/prefs/dislike/{airline}")
async def dislike(airline: str):
    if not airline.isalnum() or len(airline) > 3:
        raise HTTPException(400, "airline code expected")
    return {"disliked_airlines": dislike_airline(store, airline)}


@app.get("/health")
async def health():
    return {"ok": True}

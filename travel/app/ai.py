"""Free-text Hebrew search ("סופ"ש זול ביוון בנובמבר עד 800 ש"ח") and written recommendations.
Uses an AI model (Gemini or Claude, see llm.py) when configured, otherwise a rule-based Hebrew parser."""
import json
import logging
import re
from datetime import date, timedelta

from pydantic import BaseModel

from .airports import AIRPORTS, REGIONS, name_he
from . import llm, places_i18n
from .models import SearchQuery, Trip

log = logging.getLogger(__name__)

HE_MONTHS = {"ינואר": 1, "פברואר": 2, "מרץ": 3, "מרס": 3, "אפריל": 4, "מאי": 5, "יוני": 6, "יולי": 7,
             "אוגוסט": 8, "ספטמבר": 9, "אוקטובר": 10, "נובמבר": 11, "דצמבר": 12}
HE_PLACES = {"יוון": "greece", "קפריסין": "cyprus", "אירופה": "europe", "מזרח אירופה": "east_europe",
             "אסיה": "asia", "המזרח הרחוק": "far_east", "תאילנד": "thailand", "איים": "islands", "ים": "beach",
             "חוף": "beach", "סקי": "ski", "בארץ": "israel", "אילת": "ETM", "לכל מקום": "anywhere", "לאן שהוא": "anywhere"}
for code, a in AIRPORTS.items():
    HE_PLACES.setdefault(a["he"], code)


class ParsedQuery(BaseModel):
    destination: list[str]
    date_from: str
    date_to: str
    one_way: bool
    nights_min: int
    nights_max: int
    max_price: float  # 0 = no limit
    weekends_only: bool
    max_stops: int
    adults: int
    sort: str


def _month_window(m: int, today: date) -> tuple[date, date]:
    y = today.year if m >= today.month else today.year + 1
    start = date(y, m, 1)
    end = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    return max(start, today), end


TRIP_WORDS = re.compile(r'טיס|לטוס|טוס |דיל|זול|חופש|סופ"?ש|סוף שבוע|לילות|שבוע|מחיר|תקציב|₪|ש"ח|שקל|יעד|נופש|טיול|כרטיס|הלוך|חזור')


def looks_like_trip(text: str) -> bool:
    t = text.replace("״", '"').replace("׳", "'")
    return bool(TRIP_WORDS.search(t) or any(k in t for k in HE_PLACES) or any(k in t for k in HE_MONTHS))


def heuristic_parse(text: str, today: date | None = None) -> SearchQuery:
    today = today or date.today()
    t = text.replace("״", '"').replace("׳", "'")
    dests = [v for k, v in sorted(HE_PLACES.items(), key=lambda kv: -len(kv[0])) if k in t]
    # remove region parts swallowed by longer matches (e.g. "מזרח אירופה" vs "אירופה")
    if "east_europe" in dests and "europe" in dests:
        dests.remove("europe")
    date_from, date_to = today + timedelta(days=3), today + timedelta(days=60)
    for name, m in HE_MONTHS.items():
        if name in t:
            date_from, date_to = _month_window(m, today)
            break
    if "החודש" in t:
        date_from, date_to = today + timedelta(days=1), today + timedelta(days=30)
    if "דקה" in t and "אחרונה" in t:
        date_from, date_to = today + timedelta(days=1), today + timedelta(days=10)
    weekends = bool(re.search(r'סופ"?ש|סוף שבוע|סופש', t))
    nights_min, nights_max = (2, 3) if weekends else (3, 7)
    m = re.search(r"(\d+)\s*(?:-|עד)\s*(\d+)\s*לילות", t)
    if m:
        nights_min, nights_max = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"(\d+)\s*לילות", t)
        if m:
            nights_min = nights_max = int(m.group(1))
        elif "שבוע" in t and not weekends:
            nights_min, nights_max = 6, 8
    price = None
    m = re.search(r"(?:עד|מתחת ל-?|תקציב(?: של)?)\s*([\d,]+)", t)
    if m:
        price = float(m.group(1).replace(",", ""))
    adults = 1
    m = re.search(r"(\d+)\s*(?:אנשים|נוסעים|מבוגרים)", t)
    if m:
        adults = int(m.group(1))
    elif "זוג" in t or "שניים" in t:
        adults = 2
    one_way = "כיוון אחד" in t or "רק הלוך" in t
    return SearchQuery(
        destination=dests or ["anywhere"], date_from=date_from, date_to=date_to,
        nights_min=None if one_way else nights_min, nights_max=None if one_way else nights_max,
        max_price=price, weekends_only=weekends, adults=adults,
        max_stops=0 if "ישיר" in t else 2, allow_self_transfer="ישיר" not in t,
        sort="cheapest" if "הכי זול" in t else "best")


def _json_text(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    return raw


def _parse_system() -> str:
    today = date.today()
    return (
        "You convert a traveller's free-text request (usually Hebrew) from Israel into flight-search parameters. "
        f"Today is {today.isoformat()}. Origin is always Tel Aviv. "
        f"destination: list of IATA codes from {sorted(AIRPORTS)} and/or region keys {sorted(REGIONS)} or 'anywhere'. "
        "Pick a date window (date_from/date_to, ISO dates, outbound departure window) that matches the request; "
        "if none is given use the next 60 days. Weekend trips: weekends_only=true, nights 2-3. "
        "max_price is the total budget in ILS for all travellers, 0 if not mentioned. "
        "max_stops: 0 if they want direct flights, else 2. sort: cheapest | best | fastest.")


async def parse_text(text: str) -> SearchQuery:
    schema = ParsedQuery.model_json_schema()
    schema["additionalProperties"] = False
    raw = await llm.complete(_parse_system(), [{"role": "user", "text": text}], schema)
    if raw is None:
        return heuristic_parse(text)
    try:
        p = ParsedQuery.model_validate_json(_json_text(raw))
        return SearchQuery(
            destination=p.destination or ["anywhere"], date_from=date.fromisoformat(p.date_from),
            date_to=date.fromisoformat(p.date_to), nights_min=None if p.one_way else max(1, p.nights_min),
            nights_max=None if p.one_way else max(1, p.nights_max, p.nights_min), max_price=p.max_price or None,
            weekends_only=p.weekends_only, max_stops=p.max_stops, allow_self_transfer=p.max_stops > 0,
            adults=max(1, p.adults), sort=p.sort if p.sort in ("cheapest", "best", "fastest") else "best")
    except Exception as e:  # malformed AI output: use the rule-based parser
        log.warning("AI parse unusable, using heuristic parser: %s", e)
        return heuristic_parse(text)


def _summary(trips: list[Trip]) -> list[dict]:
    return [{"dest": t.destination_name, "price_ils": round(t.total_price), "nights": t.nights,
             "out": t.outbound.segments[0].depart.isoformat(), "stops": t.outbound.stops,
             "self_transfer": t.outbound.self_transfer, "hours": round(t.outbound.duration_min / 60, 1)} for t in trips[:8]]


REC_TEXT = {
    "he": ("לא נמצאו תוצאות. נסה להרחיב את טווח התאריכים, היעד או התקציב.", "🏆 הכי משתלם בסך הכל: {n} ב-{p} ₪", " (וגם הכי זול)",
           "💸 הכי זול: {n} ב-{p} ₪", "⚡ הכי נוח: {n}, {h} שעות טיסה",
           "💡 חלק מהמחירים הזולים מבוססים על קונקשן עצמאי — כדאי להשאיר מרווח זמן ולטוס עם תיק יד."),
    "en": ("No results. Try wider dates, more destinations or a higher budget.", "🏆 Best value overall: {n} for {p} ₪", " (also the cheapest)",
           "💸 Cheapest: {n} for {p} ₪", "⚡ Most convenient: {n}, {h} h flight",
           "💡 Some of the cheapest fares are self-transfers: leave time between flights and fly with hand luggage."),
    "ru": ("Ничего не найдено. Попробуйте расширить даты, направления или бюджет.", "🏆 Лучший вариант: {n} за {p} ₪", " (и самый дешёвый)",
           "💸 Самый дешёвый: {n} за {p} ₪", "⚡ Самый удобный: {n}, {h} ч в полёте",
           "💡 Часть дешёвых цен — с самостоятельной пересадкой: оставьте запас времени и летите с ручной кладью."),
}


def template_recommendation(trips: list[Trip], lang: str = "he") -> str:
    tx = REC_TEXT.get(lang, REC_TEXT["he"])
    if not trips:
        return tx[0]
    name = lambda t: places_i18n.name(t.destination, lang, t.destination_name)
    cheapest = min(trips, key=lambda t: t.total_price)
    fastest = min(trips, key=lambda t: t.outbound.duration_min)
    best = trips[0]
    parts = [tx[1].format(n=name(best), p=f"{best.total_price:,.0f}") + (tx[2] if cheapest is best else "")]
    if cheapest is not best:
        parts.append(tx[3].format(n=name(cheapest), p=f"{cheapest.total_price:,.0f}"))
    if fastest is not cheapest:
        m = fastest.outbound.duration_min
        parts.append(tx[4].format(n=name(fastest), h=f"{m // 60}:{m % 60:02d}"))
    if any(t.outbound.self_transfer for t in trips[:5]):
        parts.append(tx[5])
    return "\n".join(parts)


RECOMMEND_SYSTEM = ("אתה סוכן נסיעות ישראלי חסכן וכן. כתוב בעברית, קצר (עד 6 שורות), עם המלצה ברורה: "
                    "הכי משתלם, הכי זול, הכי נוח, ואזהרה אם יש קונקשן עצמאי. אל תמציא נתונים שלא מופיעים. "
                    "כל המחירים בשקלים: כתוב אותם כך: 350 ₪ (לא אירו ולא דולר). כתוב תאריכים כמו 5 בפברואר, ומשך טיסה כמו 2:30 שעות.")


LANG_NOTE = {"en": "\nWrite the answer in English. Prices in ₪ (shekels).", "ru": "\nНапиши ответ по-русски. Цены в ₪ (шекелях)."}


async def recommend(trips: list[Trip], request: str = "", lang: str = "he") -> str:
    if not trips:
        return template_recommendation(trips, lang)
    text = await llm.complete(RECOMMEND_SYSTEM + LANG_NOTE.get(lang, ""), [{"role": "user", "text":
        f"בקשה: {request}\nתוצאות: {json.dumps(_summary(trips), ensure_ascii=False)}"}])
    return text.strip() if text and text.strip() else template_recommendation(trips, lang)


class ChatTurn(BaseModel):
    reply: str
    search_request: str  # empty when no flight search is needed


CHAT_SYSTEM = (
    "אתה 'הסוכן' של אתר סוכן החופשות: עוזר אישי בעברית שעוזר לישראלים למצוא טיסות, מלונות וחופשות בזול, בעצמם, בלי סוכני נסיעות. "
    "דבר בעברית פשוטה, חמה וקצרה (עד 5 שורות). "
    "אם המשתמש מבקש טיסה, דיל, יעד, תאריכים או מחיר, כתוב ב-search_request ניסוח קצר של החיפוש בעברית "
    "(למשל: 'סופ\"ש ביוון בפברואר עד 900 ש\"ח לזוג'), וב-reply משפט קצר שאתה מחפש. "
    "אם זו שאלה כללית (ויזה, כבודה, מה לעשות ביעד, טיפים לחיסכון, מלונות וצימרים), ענה ב-reply והשאר search_request ריק. "
    "על מלונות וצימרים: תן טיפים והפנה ללשונית 'מלונות וצימרים' באתר. "
    "אל תמציא מחירים, זמני טיסה או זמינות: מחירים מגיעים רק מהחיפוש של האתר. "
    "דברים שמשתנים (ויזות, דרישות כניסה): אמור שכדאי לוודא באתר הרשמי.")


CHAT_LANG = {"en": "\nThe site is shown in English: write `reply` in English (search_request stays in Hebrew).",
             "ru": "\nСайт открыт на русском: пиши `reply` по-русски (search_request оставь на иврите)."}
CHAT_FALLBACK = {
    "he": ("מחפש לך…", "היי! 👋 אני כאן. ספרו לי לאן, מתי ובכמה, למשל: \"סופ\"ש ביוון בפברואר עד 600 שקל\", ואחפש לכם."),
    "en": ("Searching…", "Hi! 👋 Tell me where, when and your budget, for example: \"a weekend in Greece in February under 600 shekels\"."),
    "ru": ("Ищу…", "Привет! 👋 Напишите, куда, когда и какой бюджет, например: «выходные в Греции в феврале до 600 шекелей»."),
}


async def chat(history: list[dict], lang: str = "he") -> dict:
    """history: [{"role": "user"|"assistant", "text"}]. Returns {"reply", "search_request"}."""
    history = [m for m in history if m.get("text")][-12:]
    last = history[-1]["text"] if history else ""
    fb = CHAT_FALLBACK.get(lang, CHAT_FALLBACK["he"])
    raw = await llm.complete(CHAT_SYSTEM + CHAT_LANG.get(lang, ""), history, ChatTurn.model_json_schema() | {"additionalProperties": False})
    if raw is None:  # no AI right now: search only when the message looks like a trip request
        if looks_like_trip(last):
            return {"reply": fb[0], "search_request": last, "ai": False}
        return {"reply": fb[1], "search_request": "", "ai": False}
    try:
        t = ChatTurn.model_validate_json(_json_text(raw))
        return {"reply": t.reply, "search_request": t.search_request.strip(), "ai": True}
    except Exception:
        return {"reply": raw.strip(), "search_request": "", "ai": True}

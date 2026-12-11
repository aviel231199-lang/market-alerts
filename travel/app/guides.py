"""Destination guides: short, practical pages for the places people fly to most from Israel.

The text is general advice that changes slowly. Prices, entry rules and transport lines change,
so every page tells readers to check before they fly, and the live flight prices come from the search.
"""
from html import escape
from urllib.parse import quote

GUIDES: dict[str, dict] = {
    "athens": {
        "code": "ATH", "name": "אתונה", "country": "יוון", "flight": "כשעתיים", "currency": "יורו (€)",
        "season": "אפריל–יוני וספטמבר–אוקטובר: חם אבל לא לוהט. ביולי–אוגוסט חם מאוד בצהריים.",
        "intro": "אחד היעדים הכי זולים וקרובים: טיסה קצרה, הרבה טיסות ישירות כל יום, ואוכל טוב במחירים סבירים.",
        "airport": "מטרו (קו 3) ואוטובוס אקספרס X95 מגיעים ממרכז העיר לשדה. מונית במחיר קבוע לאזור המרכז.",
        "stay": "פלאקה ומונסטיראקי: הכי קרוב לאקרופוליס ולחיי הלילה. קוקאקי: שקט יותר ועדיין במרחק הליכה.",
        "tips": ["כרטיס משולב לאתרים העתיקים זול יותר מכרטיסים נפרדים", "שווה לשלב 2–3 ימים באי קרוב, כמו אגינה או הידרה, במעבורת מפיראוס",
                 "בקיץ: לבקר באקרופוליס מיד בפתיחה, לפני החום והתורים"],
        "budget": "ארוחה בטברנה: בערך 12–20 € לאדם. גירוס ברחוב: 3–5 €.",
    },
    "larnaca": {
        "code": "LCA", "name": "לרנקה", "country": "קפריסין", "flight": "כשעה", "currency": "יורו (€)",
        "season": "כמעט כל השנה. מאי–אוקטובר לחופים, החורף נעים לטיולים.",
        "intro": "הטיסה הכי קצרה לחו״ל. מתאים לסופ״ש, לחתונה אזרחית או לחופשת חוף זולה.",
        "airport": "אוטובוסים מהשדה לעיר ולערים האחרות (ניקוסיה, לימסול, איה נאפה). השדה קרוב מאוד לעיר.",
        "stay": "טיילת פיניקודס במרכז לרנקה. מי שרוצה חופים ומסיבות נוסע לאיה נאפה, ולשקט ולטבע לפאפוס.",
        "tips": ["רכב שכור נותן הכי הרבה חופש. הנהיגה בצד שמאל", "מכרות המלח ליד השדה יפים בחורף, לפעמים עם פלמינגו",
                 "כדאי לבדוק גם טיסות לפאפוס, לפעמים הן זולות יותר"],
        "budget": "ארוחה במסעדה: בערך 15–25 € לאדם.",
    },
    "rome": {
        "code": "FCO", "name": "רומא", "country": "איטליה", "flight": "כ-3.5–4 שעות", "currency": "יורו (€)",
        "season": "אפריל–יוני וספטמבר–אוקטובר. אוגוסט חם ועמוס.",
        "intro": "עיר שאפשר ללכת בה ברגל בין האתרים, עם אוכל מצוין. יש טיסות ישירות של כמה חברות.",
        "airport": "רכבת ישירה (Leonardo Express) מפיומיצ'ינו לתחנה המרכזית טרמיני. יש גם אוטובוסים זולים יותר.",
        "stay": "ליד טרמיני: זול ונוח לתחבורה. טרסטוורה ומונטי: אווירה ומסעדות.",
        "tips": ["להזמין מראש כרטיסים לקולוסיאום ולמוזיאוני הוותיקן", "ברים איטלקיים: קפה בעמידה זול יותר מבשולחן",
                 "מים מהברזיות בעיר ראויים לשתייה"],
        "budget": "פיצה או פסטה: בערך 10–18 €. אספרסו בבר: 1–2 €.",
    },
    "budapest": {
        "code": "BUD", "name": "בודפשט", "country": "הונגריה", "flight": "כ-3.5 שעות", "currency": "פורינט הונגרי (HUF). יורו לא תמיד מתקבל",
        "season": "כל השנה. בדצמבר יש שווקי חג המולד, ובקיץ מסיבות ופסטיבלים.",
        "intro": "יעד זול יחסית באירופה, עם מרחצאות תרמיים, ארכיטקטורה יפה ובארים מיוחדים.",
        "airport": "אוטובוס 100E ישירות למרכז העיר.",
        "stay": "רובע 7 (הרובע היהודי): בארים וחיי לילה. רובע 5: מרכזי ושקט יותר.",
        "tips": ["להזמין מראש כרטיסים למרחצאות סצ'ני או גלרט בסופ״ש", "לשלם במטבע המקומי. המרה בכספומט 'יורונט' יקרה",
                 "שייט על הדנובה בערב שווה את זה"],
        "budget": "ארוחה במסעדה: בערך 4,000–8,000 פורינט לאדם.",
    },
    "prague": {
        "code": "PRG", "name": "פראג", "country": "צ'כיה", "flight": "כ-4 שעות", "currency": "קורונה צ'כית (CZK)",
        "season": "אביב וסתיו. בדצמבר יש שווקי חג המולד, אבל קר.",
        "intro": "עיר אגדות עם עיר עתיקה שמורה, בירה זולה ואווירה רומנטית.",
        "airport": "אוטובוס עירוני לתחנת מטרו, או אוטובוס אקספרס לתחנת הרכבת המרכזית.",
        "stay": "העיר העתיקה ומאלה סטראנה: הכי יפה, וגם הכי יקר. וינוהרדי: שכונה נעימה וזולה יותר.",
        "tips": ["גשר קארל בבוקר מוקדם, לפני ההמונים", "לא להחליף כסף ברחוב. עדיף כספומט של בנק",
                 "הרובע היהודי ובית הקברות הישן הם ביקור חובה"],
        "budget": "ארוחה: בערך 250–450 קורונות. בירה: 50–80 קורונות.",
    },
    "tbilisi": {
        "code": "TBS", "name": "טביליסי", "country": "גאורגיה", "flight": "כ-2.5–3 שעות", "currency": "לארי גאורגי (GEL)",
        "season": "מאי–יוני וספטמבר–אוקטובר. בחורף אפשר לשלב סקי בגודאורי.",
        "intro": "אחד היעדים הכי משתלמים: אוכל מעולה וזול, טבע, יין, ואנשים מסבירי פנים.",
        "airport": "אוטובוס עירוני למרכז, או מונית דרך אפליקציה (כמו Bolt), שבדרך כלל זולה מנהג שעוצר ברחוב.",
        "stay": "העיר העתיקה ואזור רחוב רוסתוולי.",
        "tips": ["חצ'אפורי וחינקלי הם חובה", "טיול יום למצחטה ולקזבגי עם נוף להרי הקווקז",
                 "ישראלים נכנסים בלי ויזה, אבל כדאי לבדוק את התנאים לפני הטיסה"],
        "budget": "ארוחה טובה: בערך 25–45 לארי לאדם.",
    },
    "barcelona": {
        "code": "BCN", "name": "ברצלונה", "country": "ספרד", "flight": "כ-4.5–5 שעות", "currency": "יורו (€)",
        "season": "מאי–יוני וספטמבר. ביולי–אוגוסט חם ועמוס מאוד.",
        "intro": "עיר וחוף באותה חופשה: גאודי, אוכל, ים וחיי לילה.",
        "airport": "אוטובוס Aerobús למרכז העיר, או רכבת מטרמינל 2.",
        "stay": "אישמפלה (Eixample): מרכזי ונוח. גרסיה: אווירה שכונתית. הרובע הגותי: יפה אבל רועש.",
        "tips": ["להזמין מראש כרטיסים לסגרדה פמיליה ולפארק גואל", "להיזהר מכייסים, בעיקר ברמבלס ובמטרו",
                 "ארוחת ערב מתחילה מאוחר, בסביבות 21:00"],
        "budget": "טאפאס וארוחה: בערך 15–30 € לאדם.",
    },
    "paris": {
        "code": "PAR", "name": "פריז", "country": "צרפת", "flight": "כ-5 שעות", "currency": "יורו (€)",
        "season": "אביב וסתיו. בדצמבר יש קישוטי חג.",
        "intro": "קלאסיקה. יקרה יחסית, אבל יש טיסות זולות ואפשר לחסוך בלינה ובאוכל.",
        "airport": "מצ'רל דה גול: רכבת RER B למרכז. מבובה ומאורלי יש אוטובוסים ייעודיים.",
        "stay": "הרובע ה-11 וה-10: זול יותר וקרוב למטרו. המארה: מרכזי ויפה.",
        "tips": ["במוזיאונים רבים הכניסה חינם ביום ראשון הראשון בחודש (לבדוק לפני)", "קרואסון מהמאפייה השכונתית זול וטעים יותר מבתי הקפה התיירותיים",
                 "כדאי לשים לב לאיזה שדה הטיסה נוחתת, יש שלושה"],
        "budget": "ארוחה בביסטרו: בערך 20–35 € לאדם.",
    },
    "london": {
        "code": "LON", "name": "לונדון", "country": "בריטניה", "flight": "כ-5–5.5 שעות", "currency": "לירה שטרלינג (£)",
        "season": "מאי–ספטמבר. בחורף קר וחשוך מוקדם.",
        "intro": "הרבה מוזיאונים בחינם, הופעות, שווקים ופארקים. לינה יקרה.",
        "airport": "מהית'רו: רכבת Elizabeth line או קו Piccadilly. מלוטון וסטנסטד: רכבות ואוטובוסים למרכז.",
        "stay": "ליד קו מטרו טוב. אזורים כמו קינגס קרוס או שורדיץ' נוחים.",
        "tips": ["ישראלים צריכים אישור כניסה אלקטרוני (ETA) לפני הטיסה", "משלמים במטרו בכרטיס אשראי בלי מגע, יש תקרה יומית",
                 "המוזיאון הבריטי, הנשיונל גלרי ומוזיאון הטבע: חינם"],
        "budget": "ארוחה פשוטה: בערך 12–20 £.",
    },
    "dubai": {
        "code": "DXB", "name": "דובאי", "country": "איחוד האמירויות", "flight": "כ-3–3.5 שעות", "currency": "דירהם (AED)",
        "season": "נובמבר–מרץ. בקיץ חם מאוד.",
        "intro": "קניות, מגדלים, חופים ומדבר. הטיסה קצרה ויש מלונות בכל רמת מחיר.",
        "airport": "מטרו (קו אדום) מטרמינלים 1 ו-3 לעיר.",
        "stay": "מרינה ו-JBR: חוף. דאונטאון: ליד הבורג' ח'ליפה והמול.",
        "tips": ["לבדוק את דרישות הכניסה לפני הטיסה", "ספארי מדבר עם ארוחת ערב הוא חוויה פופולרית",
                 "בחורף אפשר להשתזף בחוף כשבארץ קר"],
        "budget": "ארוחה במסעדה רגילה: בערך 50–100 דירהם.",
    },
    "bangkok": {
        "code": "BKK", "name": "בנגקוק", "country": "תאילנד", "flight": "כ-11 שעות (ישירה)", "currency": "באט תאילנדי (THB)",
        "season": "נובמבר–פברואר: יבש ונעים יחסית. אפריל הכי חם. מאי–אוקטובר עונת גשמים.",
        "intro": "שער הכניסה לתאילנד: אוכל רחוב, מקדשים ושווקים. מכאן ממשיכים לאיים ולצפון.",
        "airport": "מסוורנבומי יש רכבת Airport Rail Link לעיר. מדון מואנג: אוטובוס או מונית.",
        "stay": "סוקומוויט: נוח ליד הרכבת העילית. סילום: מרכזי. קאו סאן: זול ותרמילאי.",
        "tips": ["למלא את כרטיס ההגעה הדיגיטלי (TDAC) לפני הטיסה", "אפליקציית Grab למוניות במחיר קבוע",
                 "לבוש צנוע (כתפיים וברכיים מכוסות) לכניסה למקדשים"],
        "budget": "ארוחת רחוב: בערך 50–100 באט.",
    },
    "vienna": {
        "code": "VIE", "name": "וינה", "country": "אוסטריה", "flight": "כ-4 שעות", "currency": "יורו (€)",
        "season": "כל השנה. בדצמבר יש שווקי חג המולד מהיפים באירופה.",
        "intro": "עיר אלגנטית ובטוחה, עם בתי קפה, ארמונות, מוזיקה קלאסית ותחבורה ציבורית מצוינת.",
        "airport": "רכבת S7 זולה למרכז העיר, או רכבת CAT ישירה ומהירה יותר.",
        "stay": "רבעים 1–7, קרוב לטבעת (Ringstraße).",
        "tips": ["כרטיס תחבורה ל-24/48/72 שעות משתלם", "בשבילי אופרה יש כרטיסי עמידה זולים ביום ההופעה",
                 "שניצל ושטרודל בבית קפה וינאי"],
        "budget": "ארוחה במסעדה: בערך 15–28 € לאדם.",
    },
}


def facebook_groups_url(name: str) -> str:
    """Search for Israeli Facebook groups about a destination (we don't vouch for any one group)."""
    return "https://www.facebook.com/search/groups/?q=" + quote(f"טיולים ב{name}")


def _layout(title: str, desc: str, body: str, asset_v: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{escape(title)} | סוכן החופשות</title>
  <meta name="description" content="{escape(desc)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Epilogue:wght@400;500;600;700&family=Heebo:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/site.css?v={asset_v}">
  <link rel="stylesheet" href="/static/theme.css?v={asset_v}">
  <script src="/static/bg.js?v={asset_v}"></script>
  <link rel="manifest" href="/static/manifest.webmanifest">
</head>
<body class="guide-page">
  <a class="skip-link" href="#main">דלג לתוכן</a>
  <header class="site-header a11y-target">
    <div class="container">
      <a href="/" class="brand"><span class="brand-mark" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/></svg></span>סוכן החופשות</a>
      <a href="/guides" class="back">כל המדריכים</a>
    </div>
  </header>
  <main id="main" class="guide a11y-target">{body}</main>
  <footer id="siteFooter"></footer>
  <script src="/static/site.js?v={asset_v}"></script>
</body>
</html>"""


def guide_page(slug: str, asset_v: str) -> str | None:
    g = GUIDES.get(slug)
    if not g:
        return None
    n = escape(g["name"])
    tips = "".join(f"<li>{escape(t)}</li>" for t in g["tips"])
    body = f"""
  <div class="guide-hero" style="background-image:url('/api/photo?code={g['code']}&amp;name={quote(g['name'])}')"><div>
    <span class="guide-kicker">מדריך · {escape(g['country'])}</span><h1>{n}</h1><p>{escape(g['intro'])}</p></div></div>
  <div class="guide-facts">
    <div><b>✈️ טיסה מתל אביב</b>{escape(g['flight'])}</div>
    <div><b>💶 מטבע</b>{escape(g['currency'])}</div>
    <div><b>🌤️ מתי לטוס</b>{escape(g['season'])}</div>
  </div>
  <section class="guide-live"><h2>הטיסות הכי זולות ל{n} עכשיו</h2>
    <div id="guideFlights" data-code="{g['code']}" data-name="{n}"><p class="guide-muted">מחפשים מחירים…</p></div>
    <a class="btn-guide" href="/?q={quote('טיסה ל' + g['name'])}">לחיפוש מלא ל{n} →</a></section>
  <section><h2>🚆 מהשדה לעיר</h2><p>{escape(g['airport'])}</p></section>
  <section><h2>🏨 איפה לישון</h2><p>{escape(g['stay'])}</p></section>
  <section><h2>💡 טיפים</h2><ul>{tips}</ul></section>
  <section><h2>💰 כמה זה עולה</h2><p>{escape(g['budget'])}</p></section>
  <section class="guide-community"><h2>👥 שאלות ותשובות מטיילים</h2>
    <p>בקבוצות הפייסבוק של מטיילים ישראלים מקבלים המלצות עדכניות, שואלים שאלות ומוצאים שותפים לטיול.</p>
    <a class="btn-fb" href="{facebook_groups_url(g['name'])}" target="_blank" rel="noopener">לקבוצות פייסבוק על {n}</a></section>
  <p class="guide-note">המידע כללי ונכון לזמן הכתיבה. מחירים, קווי תחבורה ודרישות כניסה משתנים, אז כדאי לבדוק לפני הטיסה.</p>
  <script>
  (async () => {{
    const box = document.getElementById("guideFlights");
    const fmt = n => Math.round(n).toLocaleString("he-IL");
    try {{
      const r = await fetch("/api/guide-flights?code=" + box.dataset.code).then(x => x.json());
      if (!r.trips?.length) {{ box.innerHTML = '<p class="guide-muted">לא מצאנו כרגע מחירים. נסו את החיפוש המלא.</p>'; return; }}
      box.innerHTML = r.trips.map(t => {{
        const a = new Date(t.outbound.segments[0].depart.slice(0, 10) + "T12:00:00");
        const d = a.toLocaleDateString("he-IL", {{day: "numeric", month: "long"}});
        return `<div class="guide-trip"><span>${{d}} · ${{t.nights ? t.nights + " לילות" : "כיוון אחד"}}</span><b>${{fmt(t.total_price)}} ₪</b></div>`;
      }}).join("");
    }} catch (e) {{ box.innerHTML = '<p class="guide-muted">לא הצלחנו לטעון מחירים כרגע.</p>'; }}
  }})();
  </script>"""
    return _layout(f"מדריך ל{g['name']}: טיסות זולות, טיפים ואיפה לישון", g["intro"], body, asset_v)


def index_page(asset_v: str) -> str:
    cards = "".join(
        f"""<a class="guide-card" href="/guide/{s}"><span class="guide-card-img" style="background-image:url('/api/photo?code={g['code']}&amp;name={quote(g['name'])}')"></span>
        <b>{escape(g['name'])}</b><small>{escape(g['country'])} · {escape(g['flight'])}</small></a>"""
        for s, g in GUIDES.items())
    body = f"""<h1 class="guide-title">מדריכי יעדים</h1>
  <p class="guide-muted">טיפים קצרים ומעשיים ליעדים הכי פופולריים מישראל, עם המחירים הכי זולים עכשיו.</p>
  <div class="guide-grid">{cards}</div>"""
    return _layout("מדריכי יעדים", "מדריכים קצרים ליעדים הפופולריים מישראל: מתי לטוס, איך מגיעים מהשדה, איפה לישון וכמה זה עולה.", body, asset_v)


def slug_for(code: str) -> str | None:
    return next((s for s, g in GUIDES.items() if g["code"] == code), None)

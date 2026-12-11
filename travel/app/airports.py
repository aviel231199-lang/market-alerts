"""Airports, regions and Hebrew names. Codes are IATA (cities use main airport)."""

AIRPORTS: dict[str, dict] = {
    "TLV": {"he": "תל אביב", "city": "Tel Aviv", "country": "IL", "lat": 32.0, "lon": 34.9, "cost": 1.0},
    "HFA": {"he": "חיפה", "city": "Haifa", "country": "IL", "lat": 32.8, "lon": 35.0, "cost": 1.0},
    "ETM": {"he": "אילת (רמון)", "city": "Eilat", "country": "IL", "lat": 29.7, "lon": 35.0, "cost": 0.9},
    "ATH": {"he": "אתונה", "city": "Athens", "country": "GR", "lat": 37.9, "lon": 23.9, "cost": 0.8},
    "SKG": {"he": "סלוניקי", "city": "Thessaloniki", "country": "GR", "lat": 40.5, "lon": 22.9, "cost": 0.7},
    "RHO": {"he": "רודוס", "city": "Rhodes", "country": "GR", "lat": 36.4, "lon": 28.1, "cost": 0.8},
    "HER": {"he": "כרתים", "city": "Heraklion", "country": "GR", "lat": 35.3, "lon": 25.2, "cost": 0.8},
    "LCA": {"he": "לרנקה", "city": "Larnaca", "country": "CY", "lat": 34.9, "lon": 33.6, "cost": 0.8},
    "PFO": {"he": "פאפוס", "city": "Paphos", "country": "CY", "lat": 34.7, "lon": 32.5, "cost": 0.8},
    "IST": {"he": "איסטנבול", "city": "Istanbul", "country": "TR", "lat": 41.3, "lon": 28.7, "cost": 0.6},
    "BUD": {"he": "בודפשט", "city": "Budapest", "country": "HU", "lat": 47.4, "lon": 19.3, "cost": 0.6},
    "PRG": {"he": "פראג", "city": "Prague", "country": "CZ", "lat": 50.1, "lon": 14.3, "cost": 0.7},
    "VIE": {"he": "וינה", "city": "Vienna", "country": "AT", "lat": 48.1, "lon": 16.6, "cost": 0.9},
    "WAW": {"he": "ורשה", "city": "Warsaw", "country": "PL", "lat": 52.2, "lon": 21.0, "cost": 0.6},
    "KRK": {"he": "קרקוב", "city": "Krakow", "country": "PL", "lat": 50.1, "lon": 19.8, "cost": 0.5},
    "SOF": {"he": "סופיה", "city": "Sofia", "country": "BG", "lat": 42.7, "lon": 23.4, "cost": 0.5},
    "OTP": {"he": "בוקרשט", "city": "Bucharest", "country": "RO", "lat": 44.6, "lon": 26.1, "cost": 0.5},
    "TBS": {"he": "טביליסי", "city": "Tbilisi", "country": "GE", "lat": 41.7, "lon": 44.95, "cost": 0.45},
    "BER": {"he": "ברלין", "city": "Berlin", "country": "DE", "lat": 52.4, "lon": 13.5, "cost": 0.9},
    "MUC": {"he": "מינכן", "city": "Munich", "country": "DE", "lat": 48.4, "lon": 11.8, "cost": 1.0},
    "FCO": {"he": "רומא", "city": "Rome", "country": "IT", "lat": 41.8, "lon": 12.2, "cost": 0.9},
    "MXP": {"he": "מילאנו", "city": "Milan", "country": "IT", "lat": 45.6, "lon": 8.7, "cost": 1.0},
    "BGY": {"he": "מילאנו ברגמו", "city": "Milan", "country": "IT", "lat": 45.7, "lon": 9.7, "cost": 1.0},
    "NAP": {"he": "נאפולי", "city": "Naples", "country": "IT", "lat": 40.9, "lon": 14.3, "cost": 0.8},
    "BCN": {"he": "ברצלונה", "city": "Barcelona", "country": "ES", "lat": 41.3, "lon": 2.1, "cost": 0.9},
    "MAD": {"he": "מדריד", "city": "Madrid", "country": "ES", "lat": 40.5, "lon": -3.6, "cost": 0.85},
    "LIS": {"he": "ליסבון", "city": "Lisbon", "country": "PT", "lat": 38.8, "lon": -9.1, "cost": 0.8},
    "PAR": {"he": "פריז", "city": "Paris", "country": "FR", "lat": 49.0, "lon": 2.5, "cost": 1.2},
    "LON": {"he": "לונדון", "city": "London", "country": "GB", "lat": 51.5, "lon": -0.1, "cost": 1.3},
    "AMS": {"he": "אמסטרדם", "city": "Amsterdam", "country": "NL", "lat": 52.3, "lon": 4.8, "cost": 1.2},
    "DXB": {"he": "דובאי", "city": "Dubai", "country": "AE", "lat": 25.3, "lon": 55.4, "cost": 1.1},
    "AUH": {"he": "אבו דאבי", "city": "Abu Dhabi", "country": "AE", "lat": 24.4, "lon": 54.6, "cost": 1.0},
    "BKK": {"he": "בנגקוק", "city": "Bangkok", "country": "TH", "lat": 13.7, "lon": 100.7, "cost": 0.45},
    "HKT": {"he": "פוקט", "city": "Phuket", "country": "TH", "lat": 8.1, "lon": 98.3, "cost": 0.55},
    "DEL": {"he": "דלהי", "city": "Delhi", "country": "IN", "lat": 28.6, "lon": 77.1, "cost": 0.35},
    "NYC": {"he": "ניו יורק", "city": "New York", "country": "US", "lat": 40.6, "lon": -73.8, "cost": 1.6},
    "SEY": {"he": "סיישל", "city": "Seychelles", "country": "SC", "lat": -4.7, "lon": 55.5, "cost": 1.4},
}

REGIONS: dict[str, list[str]] = {
    "israel": ["ETM"],
    "greece": ["ATH", "SKG", "RHO", "HER"],
    "cyprus": ["LCA", "PFO"],
    "islands": ["RHO", "HER", "LCA", "PFO", "HKT", "SEY"],
    "east_europe": ["BUD", "PRG", "WAW", "KRK", "SOF", "OTP", "TBS"],
    "europe": ["ATH", "SKG", "RHO", "HER", "LCA", "PFO", "BUD", "PRG", "VIE", "WAW", "KRK", "SOF",
               "OTP", "BER", "MUC", "FCO", "MXP", "BGY", "NAP", "BCN", "MAD", "LIS", "PAR", "LON", "AMS"],
    "asia": ["BKK", "HKT", "DEL", "DXB", "AUH", "TBS"],
    "far_east": ["BKK", "HKT", "DEL"],
    "thailand": ["BKK", "HKT"],
    "beach": ["RHO", "HER", "LCA", "PFO", "BCN", "LIS", "NAP", "HKT", "DXB", "ETM", "SEY"],
    "ski": ["MUC", "SOF", "TBS", "MXP", "VIE"],
}

REGION_HE = {
    "anywhere": "לכל מקום", "israel": "בארץ", "greece": "יוון", "cyprus": "קפריסין", "islands": "איים",
    "east_europe": "מזרח אירופה", "europe": "אירופה", "asia": "אסיה", "far_east": "המזרח הרחוק", "thailand": "תאילנד",
    "beach": "יעדי חוף", "ski": "סקי",
}

# Hubs worth trying for self-transfer (cheap low-cost bases)
HUBS = ["ATH", "LCA", "BUD", "IST", "WAW", "SOF", "OTP", "BGY", "VIE", "DXB", "AUH", "FCO"]


HOME = {"TLV", "HFA"}  # where trips start from, never an "anywhere" destination


def expand(codes: list[str], exclude: set[str] | None = None) -> list[str]:
    out: list[str] = []
    for c in codes:
        key = c.strip().lower()
        if key == "anywhere":
            out.extend(a for a in AIRPORTS if a not in HOME)
        elif key in REGIONS:
            out.extend(REGIONS[key])
        elif c.upper() in AIRPORTS:
            out.append(c.upper())
    seen, result = set(), []
    for c in out:
        if c not in seen and c not in (exclude or set()):
            seen.add(c)
            result.append(c)
    return result


# Metro/city codes some sources return instead of an airport, and airports of cities above
CITY_ALIASES = {"ROM": "FCO", "CIA": "FCO", "MIL": "MXP", "LIN": "MXP", "BUH": "OTP", "SAW": "IST", "ISL": "IST",
                "BER": "BER", "TXL": "BER", "CDG": "PAR", "ORY": "PAR", "BVA": "PAR", "LHR": "LON", "LGW": "LON",
                "LTN": "LON", "STN": "LON", "JFK": "NYC", "EWR": "NYC", "LGA": "NYC", "DMK": "BKK", "BKK": "BKK",
                "SEZ": "SEY", "PMI": "PMI", "STO": "STO"}
EXTRA_HE = {"PMI": "מיורקה", "CTA": "קטניה", "PMO": "פלרמו", "VCE": "ונציה", "BLQ": "בולוניה", "FLR": "פירנצה",
            "NCE": "ניס", "MRS": "מרסיי", "LYS": "ליון", "BRU": "בריסל", "CPH": "קופנהגן", "STO": "שטוקהולם",
            "ARN": "שטוקהולם", "OSL": "אוסלו", "HEL": "הלסינקי", "RIX": "ריגה", "VNO": "וילנה", "TLL": "טאלין",
            "BEG": "בלגרד", "ZAG": "זאגרב", "SPU": "ספליט", "DBV": "דוברובניק", "TIA": "טירנה", "TGD": "פודגוריצה",
            "SKP": "סקופיה", "VAR": "ורנה", "BOJ": "בורגס", "CLJ": "קלוז'", "KUT": "קוטאיסי", "BUS": "בטומי",
            "EVN": "ירוואן", "GYD": "באקו", "AYT": "אנטליה", "DLM": "דלמן", "BJV": "בודרום", "ADB": "איזמיר",
            "CFU": "קורפו", "JMK": "מיקונוס", "JTR": "סנטוריני", "KGS": "קוס", "CHQ": "חאניה", "ZTH": "זקינתוס",
            "JNX": "נקסוס", "PAS": "פארוס", "MJT": "לסבוס", "LXS": "למנוס", "JIK": "איקריה", "LRS": "לרוס",
            "AGP": "מלגה", "ALC": "אליקנטה", "VLC": "ולנסיה", "SVQ": "סביליה", "OPO": "פורטו", "FAO": "פארו",
            "MLA": "מלטה", "GVA": "ז'נבה", "ZRH": "ציריך", "BSL": "באזל", "FRA": "פרנקפורט", "DUS": "דיסלדורף",
            "CGN": "קלן", "HAM": "המבורג", "DUB": "דבלין", "EDI": "אדינבורו", "MAN": "מנצ'סטר", "KTW": "קטוביצה",
            "GDN": "גדנסק", "WRO": "ורוצלב", "BTS": "ברטיסלבה", "LJU": "לובליאנה", "SZG": "זלצבורג", "INN": "אינסברוק",
            "TRN": "טורינו", "GOA": "גנואה", "BRI": "בארי", "OLB": "אולביה", "CAG": "קליארי", "MLE": "מלדיביים",
            "SSH": "שארם א-שייח", "HRG": "חורגדה", "AMM": "עמאן", "AQJ": "עקבה", "RMF": "מרסה עלם", "CMN": "קזבלנקה",
            "RAK": "מרקש", "DOH": "דוחה", "BAH": "בחריין", "HKG": "הונג קונג", "SIN": "סינגפור", "NRT": "טוקיו",
            "HND": "טוקיו", "ICN": "סיאול", "BOM": "מומבאי", "GOI": "גואה", "KTM": "קטמנדו", "CMB": "קולומבו",
            "HAN": "האנוי", "SGN": "הו צ'י מין", "USM": "קוסמוי", "CNX": "צ'יאנג מאי", "MNL": "מנילה", "DPS": "באלי"}


def name_he(code: str) -> str:
    if code in AIRPORTS:
        return AIRPORTS[code]["he"]
    alias = CITY_ALIASES.get(code)
    if alias in AIRPORTS:
        return AIRPORTS[alias]["he"]
    return EXTRA_HE.get(code) or EXTRA_HE.get(alias or "", code)

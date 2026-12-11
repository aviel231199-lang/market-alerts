"""Destination names in English and Russian (Hebrew names live in airports.py)."""

PLACES: dict[str, tuple[str, str]] = {
    "TLV": ("Tel Aviv", "Тель-Авив"), "HFA": ("Haifa", "Хайфа"), "ETM": ("Eilat (Ramon)", "Эйлат (Рамон)"),
    "ATH": ("Athens", "Афины"), "SKG": ("Thessaloniki", "Салоники"), "RHO": ("Rhodes", "Родос"), "HER": ("Crete", "Крит"),
    "LCA": ("Larnaca", "Ларнака"), "PFO": ("Paphos", "Пафос"), "IST": ("Istanbul", "Стамбул"), "BUD": ("Budapest", "Будапешт"),
    "PRG": ("Prague", "Прага"), "VIE": ("Vienna", "Вена"), "WAW": ("Warsaw", "Варшава"), "KRK": ("Krakow", "Краков"),
    "SOF": ("Sofia", "София"), "OTP": ("Bucharest", "Бухарест"), "TBS": ("Tbilisi", "Тбилиси"), "BER": ("Berlin", "Берлин"),
    "MUC": ("Munich", "Мюнхен"), "FCO": ("Rome", "Рим"), "MXP": ("Milan", "Милан"), "BGY": ("Milan Bergamo", "Милан Бергамо"),
    "NAP": ("Naples", "Неаполь"), "BCN": ("Barcelona", "Барселона"), "MAD": ("Madrid", "Мадрид"), "LIS": ("Lisbon", "Лиссабон"),
    "PAR": ("Paris", "Париж"), "LON": ("London", "Лондон"), "AMS": ("Amsterdam", "Амстердам"), "DXB": ("Dubai", "Дубай"),
    "AUH": ("Abu Dhabi", "Абу-Даби"), "BKK": ("Bangkok", "Бангкок"), "HKT": ("Phuket", "Пхукет"), "DEL": ("Delhi", "Дели"),
    "NYC": ("New York", "Нью-Йорк"), "SEY": ("Seychelles", "Сейшелы"),
    "PMI": ("Mallorca", "Майорка"), "CTA": ("Catania", "Катания"), "PMO": ("Palermo", "Палермо"), "VCE": ("Venice", "Венеция"),
    "BLQ": ("Bologna", "Болонья"), "FLR": ("Florence", "Флоренция"), "NCE": ("Nice", "Ницца"), "MRS": ("Marseille", "Марсель"),
    "LYS": ("Lyon", "Лион"), "BRU": ("Brussels", "Брюссель"), "CPH": ("Copenhagen", "Копенгаген"), "STO": ("Stockholm", "Стокгольм"),
    "ARN": ("Stockholm", "Стокгольм"), "OSL": ("Oslo", "Осло"), "HEL": ("Helsinki", "Хельсинки"), "RIX": ("Riga", "Рига"),
    "VNO": ("Vilnius", "Вильнюс"), "TLL": ("Tallinn", "Таллин"), "BEG": ("Belgrade", "Белград"), "ZAG": ("Zagreb", "Загреб"),
    "SPU": ("Split", "Сплит"), "DBV": ("Dubrovnik", "Дубровник"), "TIA": ("Tirana", "Тирана"), "TGD": ("Podgorica", "Подгорица"),
    "SKP": ("Skopje", "Скопье"), "VAR": ("Varna", "Варна"), "BOJ": ("Burgas", "Бургас"), "CLJ": ("Cluj", "Клуж"),
    "KUT": ("Kutaisi", "Кутаиси"), "BUS": ("Batumi", "Батуми"), "EVN": ("Yerevan", "Ереван"), "GYD": ("Baku", "Баку"),
    "AYT": ("Antalya", "Анталья"), "DLM": ("Dalaman", "Даламан"), "BJV": ("Bodrum", "Бодрум"), "ADB": ("Izmir", "Измир"),
    "CFU": ("Corfu", "Корфу"), "JMK": ("Mykonos", "Миконос"), "JTR": ("Santorini", "Санторини"), "KGS": ("Kos", "Кос"),
    "CHQ": ("Chania", "Ханья"), "ZTH": ("Zakynthos", "Закинф"), "JNX": ("Naxos", "Наксос"), "PAS": ("Paros", "Парос"),
    "MJT": ("Lesbos", "Лесбос"), "LXS": ("Lemnos", "Лемнос"), "JIK": ("Ikaria", "Икария"), "LRS": ("Leros", "Лерос"),
    "AGP": ("Malaga", "Малага"), "ALC": ("Alicante", "Аликанте"), "VLC": ("Valencia", "Валенсия"), "SVQ": ("Seville", "Севилья"),
    "OPO": ("Porto", "Порту"), "FAO": ("Faro", "Фару"), "MLA": ("Malta", "Мальта"), "GVA": ("Geneva", "Женева"),
    "ZRH": ("Zurich", "Цюрих"), "BSL": ("Basel", "Базель"), "FRA": ("Frankfurt", "Франкфурт"), "DUS": ("Dusseldorf", "Дюссельдорф"),
    "CGN": ("Cologne", "Кёльн"), "HAM": ("Hamburg", "Гамбург"), "DUB": ("Dublin", "Дублин"), "EDI": ("Edinburgh", "Эдинбург"),
    "MAN": ("Manchester", "Манчестер"), "KTW": ("Katowice", "Катовице"), "GDN": ("Gdansk", "Гданьск"), "WRO": ("Wroclaw", "Вроцлав"),
    "BTS": ("Bratislava", "Братислава"), "LJU": ("Ljubljana", "Любляна"), "SZG": ("Salzburg", "Зальцбург"), "INN": ("Innsbruck", "Инсбрук"),
    "TRN": ("Turin", "Турин"), "GOA": ("Genoa", "Генуя"), "BRI": ("Bari", "Бари"), "OLB": ("Olbia", "Ольбия"),
    "CAG": ("Cagliari", "Кальяри"), "MLE": ("Maldives", "Мальдивы"), "SSH": ("Sharm el-Sheikh", "Шарм-эль-Шейх"),
    "HRG": ("Hurghada", "Хургада"), "AMM": ("Amman", "Амман"), "AQJ": ("Aqaba", "Акаба"), "RMF": ("Marsa Alam", "Марса-Алам"),
    "CMN": ("Casablanca", "Касабланка"), "RAK": ("Marrakesh", "Марракеш"), "DOH": ("Doha", "Доха"), "BAH": ("Bahrain", "Бахрейн"),
    "HKG": ("Hong Kong", "Гонконг"), "SIN": ("Singapore", "Сингапур"), "NRT": ("Tokyo", "Токио"), "HND": ("Tokyo", "Токио"),
    "ICN": ("Seoul", "Сеул"), "BOM": ("Mumbai", "Мумбаи"), "GOI": ("Goa", "Гоа"), "KTM": ("Kathmandu", "Катманду"),
    "CMB": ("Colombo", "Коломбо"), "HAN": ("Hanoi", "Ханой"), "SGN": ("Ho Chi Minh City", "Хошимин"), "USM": ("Koh Samui", "Самуи"),
    "CNX": ("Chiang Mai", "Чиангмай"), "MNL": ("Manila", "Манила"), "DPS": ("Bali", "Бали"),
}

# Region names shown as chips
REGIONS_I18N: dict[str, tuple[str, str]] = {
    "anywhere": ("Anywhere", "Куда угодно"), "israel": ("In Israel", "По Израилю"), "greece": ("Greece", "Греция"),
    "cyprus": ("Cyprus", "Кипр"), "islands": ("Islands", "Острова"), "europe": ("Europe", "Европа"),
    "east_europe": ("Eastern Europe", "Восточная Европа"), "beach": ("Beach destinations", "Пляжный отдых"), "asia": ("Asia", "Азия"),
    "far_east": ("Far East", "Дальний Восток"), "thailand": ("Thailand", "Таиланд"), "ski": ("Ski", "Лыжи"),
}


def name(code: str, lang: str, fallback: str) -> str:
    if lang == "en" and code in PLACES:
        return PLACES[code][0]
    if lang == "ru" and code in PLACES:
        return PLACES[code][1]
    return fallback


def hebrew_map() -> dict[str, list[str]]:
    """Hebrew place name -> [English, Russian], for translating names the page shows."""
    from .airports import AIRPORTS, EXTRA_HE, REGION_HE
    out: dict[str, list[str]] = {}
    for code, (en, ru) in PLACES.items():
        he = AIRPORTS.get(code, {}).get("he") or EXTRA_HE.get(code)
        if he:
            out.setdefault(he, [en, ru])
    for key, he in REGION_HE.items():
        if key in REGIONS_I18N:
            out.setdefault(he, list(REGIONS_I18N[key]))
    return out

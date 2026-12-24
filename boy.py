import os
import json
import hmac
import html
import math
import calendar
import sqlite3
import urllib.parse
import urllib.request
from datetime import date
from flask import Flask, request, jsonify

# ==================================================
# SETTINGS
# ==================================================

app = Flask(__name__)
# Reject oversized webhook payloads before parsing them.
app.config['MAX_CONTENT_LENGTH'] = 1 * 1024 * 1024  # 1 MiB

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
OMDB_API_KEY = os.getenv("OMDB_API_KEY", "")

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
TMDB_API = "https://api.themoviedb.org/3"
TMDB_IMAGE = "https://image.tmdb.org/t/p/w500"
DB_PATH = os.getenv("DB_PATH", "cinema_watch.db")
PUBLISH_CHANNEL_ID = os.getenv("PUBLISH_CHANNEL_ID", "@cinemawatchksa")

ACTIVE_MESSAGES = {}
SEARCH_MODE = {}
LAST_SEARCH = {}
PENDING_ACTION = {}

# ==================================================
# MOVIE WATCH CHANNELS
# ==================================================

MOVIE_WATCH_CHANNELS = {
    ("The Black Hole", "2008"): "https://t.me/theblackholemovie",
}

# ==================================================
# SERIES WATCH CHANNELS
# ==================================================

SERIES_WATCH_CHANNELS = {
    "Ms. Marvel": "https://t.me/+C2B7wx43ij1jYWZi",
    "The Punisher": "https://t.me/+4E3e-T8e7eI3NGFi",
    "Jessica Jones": "https://t.me/+uP_SD9A_cWxiODFi",
    "Luke Cage": "https://t.me/+xc6Mcrt5rNU2ZWZi",
    "Spider-Noir": "https://t.me/+_ej52Q3lS4lmOTBi",
    "Agent Carter": "https://t.me/+lhq0dHdeYTs0YjMy",
    "Agents of S.H.I.E.L.D.": "https://t.me/AgentsofSHIELDM",
    "Vision Quest": "https://t.me/+TLy0tAVChBhlYzNi",
    "What If...?": "https://t.me/+5zRJYQBpGv0yODQy",
    "I Am Groot": "https://t.me/+DIoixvd1FuM0YjM6",
    "Your Friendly Neighborhood Spider-Man": "https://t.me/+T06itQCWn-0wYTgy",
    "Inhumans": "https://t.me/+wIuW8TAkLLI0ZWU6",
    "X-Men '97": "https://t.me/+ZklKoQxGE3I5ZTQy",
    "Eyes of Wakanda": "https://t.me/+4bi-GJlapno3YzQ6",
    "Marvel Zombies": "https://t.me/+g9A9mKByVYMxOGFi",
    "Wonder Man": "https://t.me/+eLdqRzH6JXU3OTVi",
    "WandaVision": "https://t.me/+prnZnVjUozI3NDY6",
    "The Falcon and the Winter Soldier": "https://t.me/+vCx0Ad7gALM5Mjdi",
    "Loki": "https://t.me/+l8qRi0-RjCE5ZDJi",
    "Moon Knight": "https://t.me/+1B9qq8S5lKZiYmY6",
    "She-Hulk: Attorney at Law": "https://t.me/+lfwBd-LTS9w3NGMy",
    "Secret Invasion": "https://t.me/+cHuYbi5v9yRjNzBi",
    "Echo": "https://t.me/+iqLMgo2b3bg5MzQy",
    "Agatha All Along": "https://t.me/+ulC19cO2RYVlMmZi",
    "Ironheart": "https://t.me/+B0cIl5UF914yNDgy",
    "Hawkeye": "https://t.me/+Mr-CFMTskY4wY2Ji",
    "Dexter: Resurrection": "https://t.me/dexterresurrection9",
    # ---- أعمال أخرى (أضيفت لاحقًا) ----
    "Dexter": "https://t.me/wadawdwad5",
    "The Walking Dead": "https://t.me/TheWAIking",
    "Peaky Blinders": "https://t.me/peakibal",
    "Game of Thrones": "https://t.me/wdadwdawds",
    "Mr. Robot": "https://t.me/mrrobot_7",
    "Severance": "https://t.me/Severance_e5",
    "Fargo": "https://t.me/FARGO_SMSM",
    "The Sopranos": "https://t.me/hh_req",
    "The Sandman": "https://t.me/sandman_012",
    "Lost": "https://t.me/ninwodw",
    "Sherlock": "https://t.me/Sherlockas",
}

# ==================================================
# ROAD TO AVENGERS: DOOMSDAY
# ==================================================
# القائمة لتنظيم الأعمال داخل البوت، وليست بالضرورة ترتيب مشاهدة زمنيًا.
# search = الاسم المستخدم للبحث في TMDB، year = سنة الإصدار للتأكد من العمل الصحيح.

DOOMSDAY_LIST = [
    {"label": "X-Men", "type": "movie", "search": "X-Men", "year": "2000"},
    {"label": "X2", "type": "movie", "search": "X2", "year": "2003"},
    {"label": "Captain America: The First Avenger", "type": "movie",
     "search": "Captain America: The First Avenger", "year": "2011"},
    {"label": "The Avengers", "type": "movie", "search": "The Avengers", "year": "2012"},
    {"label": "Avengers: Infinity War", "type": "movie",
     "search": "Avengers: Infinity War", "year": "2018"},
    {"label": "Avengers: Endgame", "type": "movie",
     "search": "Avengers: Endgame", "year": "2019"},
    {"label": "Loki", "type": "tv", "search": "Loki", "year": "2021"},
    {"label": "Shang-Chi", "type": "movie", "search": "Shang-Chi", "year": "2021"},
    {"label": "Spider-Man: No Way Home", "type": "movie",
     "search": "Spider-Man: No Way Home", "year": "2021"},
    {"label": "Doctor Strange in the Multiverse of Madness", "type": "movie",
     "search": "Doctor Strange in the Multiverse of Madness", "year": "2022"},
    {"label": "Black Panther: Wakanda Forever", "type": "movie",
     "search": "Black Panther: Wakanda Forever", "year": "2022"},
    {"label": "Deadpool & Wolverine", "type": "movie",
     "search": "Deadpool & Wolverine", "year": "2024"},
    {"label": "Thunderbolts*", "type": "movie", "search": "Thunderbolts", "year": "2025"},
    {"label": "Fantastic Four: First Steps", "type": "movie",
     "search": "The Fantastic Four: First Steps", "year": "2025"},
]

DOOMSDAY_CACHE = {}

# ==================================================
# ARABIC TITLES
# ==================================================

ARABIC_NAMES = {
    "Interstellar": "إنترستيلر",
    "Inception": "إنسبشن",
    "The Dark Knight": "ذا دارك نايت",
    "Avatar": "أفاتار",
    "Titanic": "تايتانيك",
    "Joker": "جوكر",
    "Oppenheimer": "أوبنهايمر",
    "Dune": "ديون",
    "The Shawshank Redemption": "الخلاص من شاوشانك",
    "Fight Club": "فايت كلوب",
    "The Godfather": "العراب",
    "Pulp Fiction": "بالب فيكشن",
    "Forrest Gump": "فورست غامب",
    "The Matrix": "ذا ماتريكس",
    "Gladiator": "غلاديتور",
    "Whiplash": "ويبلاش",
    "The Green Mile": "الميل الأخضر",
    "Parasite": "باراسايت",
    "Logan": "لوغان",
    "Deadpool": "ديدبول",
    "Deadpool 2": "ديدبول 2",
    "The Avengers": "ذا أفنجرز",
    "Avengers: Endgame": "أفنجرز: إندغيم",
    "Avengers: Infinity War": "أفنجرز: إنفينيتي وور",
    "Spider-Man: No Way Home": "سبايدرمان: نو واي هوم",
    "Breaking Bad": "بريكنغ باد",
    "Game of Thrones": "قيم أوف ثرونز",
    "The Last of Us": "ذا لاست أوف أس",
    "The Boys": "ذا بويز",
    "Dark": "دارك",
    "Dexter": "ديكستر",
    "Loki": "لوكي",
    "WandaVision": "واندا فيجن",
}

LETTERBOXD_RATINGS = {}

# ==================================================
# DATABASE
# ==================================================

def db():
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS watchlist (
                user_id INTEGER,
                media_type TEXT,
                item_id INTEGER,
                status TEXT,
                PRIMARY KEY(user_id, media_type, item_id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS user_ratings (
                user_id INTEGER,
                media_type TEXT,
                item_id INTEGER,
                rating INTEGER,
                review TEXT DEFAULT '',
                PRIMARY KEY(user_id, media_type, item_id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                user_id INTEGER,
                media_type TEXT,
                item_id INTEGER,
                release_date TEXT,
                notified INTEGER DEFAULT 0,
                PRIMARY KEY(user_id, media_type, item_id)
            )
        """)


init_db()

# ==================================================
# TELEGRAM
# ==================================================

def telegram(method, data=None):
    if not BOT_TOKEN:
        return {}

    url = f"{TELEGRAM_API}/{method}"
    payload = json.dumps(data or {}).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        # Never print request URLs: Telegram API URLs contain the bot token.
        print(f"Telegram API request failed ({method}).")
        return {}


def delete_message(chat_id, message_id):
    if message_id:
        telegram("deleteMessage", {
            "chat_id": chat_id,
            "message_id": message_id
        })


def clear_screen(chat_id):
    message_id = ACTIVE_MESSAGES.pop(chat_id, None)
    if message_id:
        delete_message(chat_id, message_id)


def save_message(chat_id, result):
    try:
        message_id = result["result"]["message_id"]
        ACTIVE_MESSAGES[chat_id] = message_id
        return message_id
    except Exception:
        return None


def send_message(chat_id, text, reply_markup=None):
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }

    if reply_markup:
        data["reply_markup"] = reply_markup

    result = telegram("sendMessage", data)
    save_message(chat_id, result)
    return result


def send_photo(chat_id, photo, caption, reply_markup=None):
    data = {
        "chat_id": chat_id,
        "photo": photo,
        "caption": caption[:1024],
        "parse_mode": "HTML"
    }

    if reply_markup:
        data["reply_markup"] = reply_markup

    result = telegram("sendPhoto", data)

    if result.get("ok"):
        save_message(chat_id, result)
        return result

    return send_message(chat_id, caption, reply_markup)


def answer_callback(callback_id, text=None):
    data = {"callback_query_id": callback_id}

    if text:
        data["text"] = text
        data["show_alert"] = True

    telegram("answerCallbackQuery", data)

# ==================================================
# TMDB
# ==================================================

def tmdb(endpoint, params=None, language="en-US"):
    if not TMDB_API_KEY:
        return {}

    params = dict(params or {})
    params["api_key"] = TMDB_API_KEY
    params["language"] = language

    query = urllib.parse.urlencode(params)
    url = f"{TMDB_API}{endpoint}?{query}"

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "CinemaWatchBot/2.0"}
        )

        with urllib.request.urlopen(req, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    except Exception as e:
        print("TMDB error:", e)
        report_error("TMDB", e)
        return {}


def get_title(item, media_type):
    if media_type == "movie":
        return item.get("title") or item.get("original_title") or "Unknown"

    return item.get("name") or item.get("original_name") or "Unknown"


def get_year(item, media_type):
    field = "release_date" if media_type == "movie" else "first_air_date"
    return (item.get(field) or "")[:4] or "غير معروف"


def arabic_title(title):
    return ARABIC_NAMES.get(title, "غير متوفر")


def esc(value):
    return html.escape(str(value or ""))


def media_label(media_type):
    return "فيلم" if media_type == "movie" else "مسلسل"


def get_poster(media_type, item_id, fallback=None):
    endpoint = f"/{media_type}/{item_id}/images"

    images = tmdb(endpoint, {
        "include_image_language": "ar,en,null"
    })

    posters = images.get("posters", [])

    arabic = [p for p in posters if p.get("iso_639_1") == "ar"]
    english = [p for p in posters if p.get("iso_639_1") == "en"]
    no_language = [p for p in posters if p.get("iso_639_1") is None]

    for group in [arabic, english, no_language]:
        if group:
            group.sort(
                key=lambda x: float(x.get("vote_average", 0)),
                reverse=True
            )
            return TMDB_IMAGE + group[0]["file_path"]

    if fallback:
        return TMDB_IMAGE + fallback

    return None


def get_imdb_rating(imdb_id):
    if not OMDB_API_KEY:
        return "غير مضبوط"

    if not imdb_id:
        return "غير متوفر"

    params = urllib.parse.urlencode({
        "i": imdb_id,
        "apikey": OMDB_API_KEY
    })

    try:
        url = f"https://www.omdbapi.com/?{params}"

        with urllib.request.urlopen(url, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        rating = data.get("imdbRating")

        if rating and rating != "N/A":
            return rating + "/10"

    except Exception as e:
        print("OMDb error:", e)

    return "غير متوفر"


def get_letterboxd_rating(item_id):
    return LETTERBOXD_RATINGS.get(item_id, "غير متوفر")

# ==================================================
# MAIN MENU
# ==================================================

def main_keyboard():
    return {
        "keyboard": [
            [{"text": "🔎 بحث"}],
            [{"text": "🔥 أفضل 50 فيلم"},
             {"text": "🔥 أفضل 50 مسلسل"}],
            [{"text": "✨ شاهد الحصري!"}],
            [{"text": "⚡ الطريق إلى Avengers: Doomsday"}],
            [{"text": "🌙 اختر لي الليلة"},
             {"text": "🗂 سلاسل جاهزة"}],
            [{"text": "📚 قائمتي"},
             {"text": "🎯 ترشيحات"}],
            [{"text": "📅 الإصدارات القادمة"}],
            [{"text": "📩 اقتراح / مشكلة"}]
        ],
        "resize_keyboard": True
    }


def show_main_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    send_message(
        chat_id,
        "🎬 <b>CINEMA WATCH</b>\n\n"
        "منصة الأفلام والمسلسلات الخاصة بك.\n"
        "اختر الخدمة:",
        main_keyboard()
    )

# ==================================================
# SEARCH
# ==================================================

def start_search(chat_id):
    SEARCH_MODE[chat_id] = True
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    send_message(chat_id, "🔎 اكتب اسم الفيلم أو المسلسل أو الممثل (بالإنجليزي أو العربي):")


def search_tmdb(query):
    result = tmdb("/search/multi", {
        "query": query,
        "include_adult": "false",
        "page": 1
    })

    if not result.get("results") and has_arabic(query):
        result = tmdb("/search/multi", {
            "query": query,
            "include_adult": "false",
            "page": 1
        }, language="ar")

    items = []

    for item in result.get("results", []):
        media_type = item.get("media_type")

        if media_type not in ["movie", "tv"]:
            continue

        items.append({
            "id": item["id"],
            "media_type": media_type,
            "title": get_title(item, media_type),
            "year": get_year(item, media_type),
            "rating": item.get("vote_average", 0),
            "poster": item.get("poster_path")
        })

    return items[:10]


def search_buttons(results):
    buttons = []

    for item in results:
        title = item["title"]
        arabic = arabic_title(title)

        label = (
            f"{title} ({arabic})"
            if arabic != "غير متوفر"
            else title
        )

        buttons.append([{
            "text": f"{label} · {item['year']}",
            "callback_data": (
                f"item:{item['media_type']}:{item['id']}:search:0"
            )
        }])

    return buttons


def show_search_results(chat_id, query):
    clear_screen(chat_id)

    results = search_tmdb(query)
    LAST_SEARCH[chat_id] = results
    log_search(chat_id, query, len(results))

    if not results:
        send_message(
            chat_id,
            "ما لقيت نتائج مطابقة.",
            {
                "inline_keyboard": [
                    [{"text": "🔎 بحث جديد", "callback_data": "search_again"}],
                    [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
                ]
            }
        )
        return

    buttons = search_buttons(results)
    buttons.extend(search_people_buttons(query))

    buttons.append([
        {"text": "🔎 بحث جديد", "callback_data": "search_again"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"🔎 نتائج البحث عن: <b>{esc(query)}</b>\n\nاختر العمل:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# TOP 50
# ==================================================

def get_top50(media_type):
    endpoint = (
        "/movie/top_rated"
        if media_type == "movie"
        else "/tv/top_rated"
    )

    minimum_votes = 500 if media_type == "movie" else 200
    items = []

    for page in range(1, 6):
        result = tmdb(endpoint, {
            "page": page,
            "vote_count.gte": minimum_votes
        })

        items.extend(result.get("results", []))

    return items[:50]


def show_top50(chat_id, media_type, page=1):
    clear_screen(chat_id)

    items = get_top50(media_type)

    if not items:
        send_message(chat_id, "تعذر تحميل القائمة حاليًا.")
        return

    start = (page - 1) * 10
    selected = items[start:start + 10]

    title = "أفضل 50 فيلم" if media_type == "movie" else "أفضل 50 مسلسل"

    buttons = []

    for index, item in enumerate(selected, start=start + 1):
        name = get_title(item, media_type)
        rating = float(item.get("vote_average", 0))

        buttons.append([{
            "text": f"{index}. {name} ⭐ {rating:.1f}",
            "callback_data": f"item:{media_type}:{item['id']}:top:{page}"
        }])

    navigation = []

    if page > 1:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"top:{media_type}:{page - 1}"
        })

    if page < 5:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"top:{media_type}:{page + 1}"
        })

    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"🔥 <b>{title}</b>\nالصفحة {page} من 5\n\nاختر العمل:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# EXCLUSIVES
# ==================================================

def five_months_ago():
    today = date.today()
    month = today.month - 5
    year = today.year

    while month <= 0:
        month += 12
        year -= 1

    day = min(today.day, calendar.monthrange(year, month)[1])
    return date(year, month, day).isoformat()


def get_recent_exclusives(media_type, mode="recent"):
    today = date.today().isoformat()
    start_date = five_months_ago()

    if media_type == "movie":
        endpoint = "/discover/movie"
        date_params = {
            "primary_release_date.gte": start_date,
            "primary_release_date.lte": today
        }
        minimum_votes = 50
    else:
        endpoint = "/discover/tv"
        date_params = {
            "first_air_date.gte": start_date,
            "first_air_date.lte": today
        }
        minimum_votes = 20

    if mode == "trending":
        endpoint = (
            "/trending/movie/week"
            if media_type == "movie"
            else "/trending/tv/week"
        )
        date_params = {}
        minimum_votes = 0

    items = []

    for page in range(1, 4):
        params = {
            **date_params,
            "sort_by": "popularity.desc",
            "vote_count.gte": minimum_votes,
            "vote_average.gte": 6,
            "page": page
        }

        result = tmdb(endpoint, params)
        items.extend(result.get("results", []))

    if not items:
        return []

    max_popularity = max(
        [float(x.get("popularity", 0)) for x in items] or [1]
    ) or 1

    max_votes = max(
        [int(x.get("vote_count", 0)) for x in items] or [1]
    ) or 1

    for item in items:
        popularity = float(item.get("popularity", 0))
        rating = float(item.get("vote_average", 0))
        votes = int(item.get("vote_count", 0))

        score = (
            (popularity / max_popularity) * 0.50
            + (rating / 10) * 0.35
            + (
                math.log1p(votes) / math.log1p(max_votes)
            ) * 0.15
        )

        item["_score"] = score

    items.sort(key=lambda x: x.get("_score", 0), reverse=True)

    unique = {}
    for item in items:
        unique[item["id"]] = item

    return list(unique.values())[:10]


def show_exclusive_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    clear_screen(chat_id)

    buttons = [
        [{"text": "🎬 أحدث الأفلام", "callback_data": "exclusive:movie:recent"}],
        [{"text": "📺 أحدث المسلسلات", "callback_data": "exclusive:tv:recent"}],
        [{"text": "🔥 رائج هذا الأسبوع - أفلام", "callback_data": "exclusive:movie:trending"}],
        [{"text": "🔥 رائج هذا الأسبوع - مسلسلات", "callback_data": "exclusive:tv:trending"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]

    send_message(
        chat_id,
        "✨ <b>شاهد الحصري!</b>\n\n"
        "أحدث الأعمال والأكثر رواجًا وتقييمًا.",
        {"inline_keyboard": buttons}
    )


def show_exclusive_list(chat_id, media_type, mode="recent"):
    clear_screen(chat_id)

    items = get_recent_exclusives(media_type, mode)

    if not items:
        send_message(chat_id, "ما قدرت أجيب أعمال حاليًا.")
        return

    buttons = []

    for index, item in enumerate(items, start=1):
        name = get_title(item, media_type)
        rating = float(item.get("vote_average", 0))

        buttons.append([{
            "text": f"{index}. {name} ⭐ {rating:.1f}",
            "callback_data": (
                f"item:{media_type}:{item['id']}:exclusive:1"
            )
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "exclusive_menu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    label = "الأفلام" if media_type == "movie" else "المسلسلات"
    heading = "الأكثر رواجًا هذا الأسبوع" if mode == "trending" else "آخر خمسة أشهر"

    send_message(
        chat_id,
        f"✨ <b>{label}</b>\n{heading}\n\nاختر العمل:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# ROAD TO AVENGERS: DOOMSDAY
# ==================================================

def show_doomsday(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    buttons = []

    for index, entry in enumerate(DOOMSDAY_LIST):
        suffix = " 📺" if entry["type"] == "tv" else ""

        buttons.append([{
            "text": f"{index + 1}. {entry['label']}{suffix}",
            "callback_data": f"doom:{index}"
        }])

    buttons.append([
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "⚡ <b>الطريق إلى Avengers: Doomsday</b>\n\n"
        "أعمال تساعدك تتابع الطريق إلى Avengers: Doomsday.\n"
        "القائمة لتنظيم الأعمال، وليست بالضرورة ترتيب مشاهدة زمنيًا.\n\n"
        "اختر العمل:",
        {"inline_keyboard": buttons}
    )


def resolve_doomsday_item(index):
    if index in DOOMSDAY_CACHE:
        return DOOMSDAY_CACHE[index]

    if index < 0 or index >= len(DOOMSDAY_LIST):
        return None

    entry = DOOMSDAY_LIST[index]
    media_type = entry["type"]

    params = {
        "query": entry["search"],
        "include_adult": "false",
        "page": 1
    }

    if entry.get("year"):
        if media_type == "movie":
            params["year"] = entry["year"]
        else:
            params["first_air_date_year"] = entry["year"]

    result = tmdb(f"/search/{media_type}", params)
    results = result.get("results", [])

    if not results:
        return None

    found = (media_type, int(results[0]["id"]))
    DOOMSDAY_CACHE[index] = found
    return found


def show_doomsday_item(chat_id, index):
    found = resolve_doomsday_item(index)

    if not found:
        clear_screen(chat_id)

        send_message(
            chat_id,
            "تعذر تحميل هذا العمل حاليًا.",
            {
                "inline_keyboard": [[
                    {"text": "⬅️ رجوع", "callback_data": "doomsday_menu"},
                    {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
                ]]
            }
        )
        return

    media_type, item_id = found
    show_details(chat_id, media_type, item_id, "doomsday", 0)

# ==================================================
# WATCHLIST
# ==================================================

def add_watchlist(user_id, media_type, item_id, status):
    with db() as con:
        con.execute("""
            INSERT INTO watchlist(user_id, media_type, item_id, status)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, media_type, item_id)
            DO UPDATE SET status=excluded.status
        """, (user_id, media_type, item_id, status))


def remove_watchlist(user_id, media_type, item_id):
    with db() as con:
        con.execute("""
            DELETE FROM watchlist
            WHERE user_id=? AND media_type=? AND item_id=?
        """, (user_id, media_type, item_id))


def get_watchlist(user_id, status=None):
    with db() as con:
        if status:
            rows = con.execute("""
                SELECT * FROM watchlist
                WHERE user_id=? AND status=?
                ORDER BY rowid DESC
            """, (user_id, status)).fetchall()
        else:
            rows = con.execute("""
                SELECT * FROM watchlist
                WHERE user_id=?
                ORDER BY rowid DESC
            """, (user_id,)).fetchall()

    return rows


def show_watchlist_menu(chat_id):
    clear_screen(chat_id)

    buttons = [
        [{"text": "📌 أبغى أشوفه", "callback_data": "list:want"}],
        [{"text": "✅ شاهدته", "callback_data": "list:watched"}],
        [{"text": "❤️ المفضلة", "callback_data": "list:fav"}],
        [{"text": "⭐ تقييماتي", "callback_data": "myratings"}],
        [{"text": "📍 مسلسلاتي (المتابعة)", "callback_data": "mytrack"}],
        [{"text": "📊 إحصائياتي", "callback_data": "stats"},
         {"text": "📝 مراجعاتي", "callback_data": "myreviews"}],
        [{"text": "📤 قائمتي كنص", "callback_data": "exportlist"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]

    send_message(
        chat_id,
        "📚 <b>قائمتي الشخصية</b>\n\nاختر القائمة:",
        {"inline_keyboard": buttons}
    )


def show_watchlist(chat_id, status):
    clear_screen(chat_id)

    rows = get_watchlist(chat_id, status)

    if not rows:
        send_message(
            chat_id,
            "القائمة فاضية حاليًا.",
            {
                "inline_keyboard": [[
                    {"text": "⬅️ رجوع", "callback_data": "watchmenu"}
                ]]
            }
        )
        return

    buttons = []

    for row in rows[:20]:
        media_type = row["media_type"]
        item_id = row["item_id"]

        details = tmdb(f"/{media_type}/{item_id}")

        if not details:
            continue

        title = get_title(details, media_type)

        buttons.append([{
            "text": title[:55],
            "callback_data": f"item:{media_type}:{item_id}:list:0"
        }])

        buttons.append([{
            "text": f"🗑 حذف {title[:35]}",
            "callback_data": f"remove:{media_type}:{item_id}:{status}"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "watchmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "📚 <b>قائمتك</b>",
        {"inline_keyboard": buttons}
    )

# ==================================================
# USER RATINGS AND REVIEWS
# ==================================================

def save_user_rating(user_id, media_type, item_id, rating):
    with db() as con:
        con.execute("""
            INSERT INTO user_ratings(user_id, media_type, item_id, rating)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, media_type, item_id)
            DO UPDATE SET rating=excluded.rating
        """, (user_id, media_type, item_id, rating))


def save_user_review(user_id, media_type, item_id, review):
    with db() as con:
        con.execute("""
            INSERT INTO user_ratings(user_id, media_type, item_id, rating, review)
            VALUES (?, ?, ?, 0, ?)
            ON CONFLICT(user_id, media_type, item_id)
            DO UPDATE SET review=excluded.review
        """, (user_id, media_type, item_id, review))


def get_user_rating(user_id, media_type, item_id):
    with db() as con:
        row = con.execute("""
            SELECT * FROM user_ratings
            WHERE user_id=? AND media_type=? AND item_id=?
        """, (user_id, media_type, item_id)).fetchone()

    return row


def show_rating_buttons(chat_id, media_type, item_id):
    clear_screen(chat_id)

    buttons = []

    for rating in range(1, 6):
        buttons.append([{
            "text": "⭐" * rating,
            "callback_data": f"rate:{media_type}:{item_id}:{rating}"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": f"item:{media_type}:{item_id}:search:0"}
    ])

    send_message(
        chat_id,
        "⭐ <b>قيّم العمل من 5 نجوم:</b>",
        {"inline_keyboard": buttons}
    )


def show_my_ratings(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT * FROM user_ratings
            WHERE user_id=?
            ORDER BY rowid DESC
        """, (chat_id,)).fetchall()

    if not rows:
        send_message(chat_id, "ما عندك تقييمات حتى الآن.")
        return

    buttons = []

    for row in rows[:20]:
        media_type = row["media_type"]
        item_id = row["item_id"]
        details = tmdb(f"/{media_type}/{item_id}")

        if not details:
            continue

        title = get_title(details, media_type)
        rating = row["rating"]

        buttons.append([{
            "text": f"{title} · {'⭐' * rating if rating else 'بدون تقييم'}",
            "callback_data": f"item:{media_type}:{item_id}:list:0"
        }])

    buttons.append([
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "⭐ <b>تقييماتك الشخصية</b>",
        {"inline_keyboard": buttons}
    )

# ==================================================
# RECOMMENDATIONS
# ==================================================

def show_recommendation_menu(chat_id):
    clear_screen(chat_id)

    buttons = [
        [{"text": "🎬 أفلام الأعلى تقييمًا", "callback_data": "recommend:movie:top"}],
        [{"text": "📺 مسلسلات الأعلى تقييمًا", "callback_data": "recommend:tv:top"}],
        [{"text": "🔥 أفلام رائجة", "callback_data": "recommend:movie:trend"}],
        [{"text": "🔥 مسلسلات رائجة", "callback_data": "recommend:tv:trend"}],
        [{"text": "🎲 عمل عشوائي", "callback_data": "recommend:movie:random"}],
        [{"text": "🎁 عمل اليوم", "callback_data": "daily"}],
        [{"text": "✨ مخصصة لي", "callback_data": "recfor"}],
        [{"text": "🎭 تصفح حسب النوع", "callback_data": "gb:start"},
         {"text": "🕰 حسب العقد", "callback_data": "dc:menu"}],
        [{"text": "🎮 تحدي المعلومات", "callback_data": "quiz:start"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]

    send_message(
        chat_id,
        "🎯 <b>الترشيحات</b>\n\nاختر نوع الترشيحات:",
        {"inline_keyboard": buttons}
    )


def show_recommendations(chat_id, media_type, mode):
    clear_screen(chat_id)

    if mode == "top":
        endpoint = "/movie/top_rated" if media_type == "movie" else "/tv/top_rated"
        params = {"page": 1}
    else:
        endpoint = "/trending/movie/week" if media_type == "movie" else "/trending/tv/week"
        params = {"page": 1}

    result = tmdb(endpoint, params)
    items = result.get("results", [])

    if mode == "random":
        result = tmdb(
            "/discover/movie" if media_type == "movie" else "/discover/tv",
            {"sort_by": "vote_average.desc", "vote_count.gte": 100}
        )
        items = result.get("results", [])

    if not items:
        send_message(chat_id, "تعذر تحميل الترشيحات.")
        return

    if mode == "random":
        import random
        selected = [random.choice(items)]
    else:
        selected = items[:10]

    buttons = []

    for item in selected:
        title = get_title(item, media_type)
        rating = float(item.get("vote_average", 0))

        buttons.append([{
            "text": f"{title} ⭐ {rating:.1f}",
            "callback_data": f"item:{media_type}:{item['id']}:recommend:0"
        }])

    buttons.append([
        {"text": "🔄 تحديث الترشيحات", "callback_data": f"recommend:{media_type}:{mode}"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🎯 <b>ترشيحات CINEMA WATCH</b>",
        {"inline_keyboard": buttons}
    )

# ==================================================
# UPCOMING RELEASES
# ==================================================

def show_upcoming_menu(chat_id):
    clear_screen(chat_id)

    buttons = [
        [{"text": "🎬 الأفلام القادمة", "callback_data": "upcoming:movie"}],
        [{"text": "📺 المسلسلات القادمة", "callback_data": "upcoming:tv"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]

    send_message(
        chat_id,
        "📅 <b>الإصدارات القادمة</b>\n\nاختر التصنيف:",
        {"inline_keyboard": buttons}
    )


def show_upcoming(chat_id, media_type):
    clear_screen(chat_id)

    endpoint = (
        "/movie/upcoming"
        if media_type == "movie"
        else "/tv/on_the_air"
    )

    result = tmdb(endpoint, {"page": 1})
    items = result.get("results", [])[:10]

    if not items:
        send_message(chat_id, "ما فيه بيانات متاحة حاليًا.")
        return

    buttons = []

    for item in items:
        title = get_title(item, media_type)
        release = (
            item.get("release_date")
            if media_type == "movie"
            else item.get("first_air_date")
        ) or "موعد غير محدد"

        buttons.append([{
            "text": f"{title} · {release}",
            "callback_data": f"item:{media_type}:{item['id']}:upcoming:0"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "upcoming_menu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "📅 <b>الأعمال القادمة</b>",
        {"inline_keyboard": buttons}
    )


def add_reminder(user_id, media_type, item_id, release_date):
    with db() as con:
        con.execute("""
            INSERT OR REPLACE INTO reminders
            (user_id, media_type, item_id, release_date, notified)
            VALUES (?, ?, ?, ?, 0)
        """, (user_id, media_type, item_id, release_date))

# ==================================================
# SIMILAR TITLES
# ==================================================

def show_similar(chat_id, media_type, item_id):
    clear_screen(chat_id)

    result = tmdb(f"/{media_type}/{item_id}/similar", {"page": 1})
    items = result.get("results", [])[:10]

    if not items:
        send_message(chat_id, "ما لقيت أعمال مشابهة.")
        return

    buttons = []

    for item in items:
        title = get_title(item, media_type)
        rating = float(item.get("vote_average", 0))

        buttons.append([{
            "text": f"{title} ⭐ {rating:.1f}",
            "callback_data": f"item:{media_type}:{item['id']}:similar:0"
        }])

    buttons.append([
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🎯 <b>أعمال مشابهة</b>",
        {"inline_keyboard": buttons}
    )

# ==================================================
# DETAILS PAGE
# ==================================================

def show_details(chat_id, media_type, item_id, origin="search", page=0):
    clear_screen(chat_id)

    details = tmdb(
        f"/{media_type}/{item_id}",
        {"append_to_response": "external_ids,credits,videos,content_ratings"}
    )

    if not details or not details.get("id"):
        send_message(chat_id, "تعذر تحميل تفاصيل العمل.")
        return

    title = get_title(details, media_type)
    arabic = arabic_title(title)
    year = get_year(details, media_type)
    log_item_view(media_type, item_id, title, year)

    rating = float(details.get("vote_average", 0))
    votes = int(details.get("vote_count", 0))
    overview = details.get("overview") or "لا يوجد وصف متاح."

    external_ids = details.get("external_ids", {})
    imdb_id = external_ids.get("imdb_id")

    imdb_rating = get_imdb_rating(imdb_id)
    letterboxd_rating = get_letterboxd_rating(item_id)

    credits = details.get("credits", {})
    cast = credits.get("cast", [])[:5]

    cast_names = ", ".join(
        actor.get("name", "")
        for actor in cast
        if actor.get("name")
    ) or "غير متوفر"

    director = "غير متوفر"

    if media_type == "movie":
        crew = credits.get("crew", [])
        for person in crew:
            if person.get("job") == "Director":
                director = person.get("name")
                break

    genres = ", ".join(
        genre.get("name", "")
        for genre in details.get("genres", [])
    ) or "غير متوفر"

    runtime = details.get("runtime")

    if media_type == "movie":
        duration = f"{runtime} دقيقة" if runtime else "غير متوفر"
    else:
        seasons = details.get("number_of_seasons", 0)
        episodes = details.get("number_of_episodes", 0)
        duration = f"{seasons} مواسم · {episodes} حلقة"

    display_name = (
        f"{esc(title)} ({esc(arabic)})"
        if arabic != "غير متوفر"
        else esc(title)
    )

    user_rating = get_user_rating(chat_id, media_type, item_id)

    user_rating_text = (
        "⭐" * user_rating["rating"]
        if user_rating and user_rating["rating"]
        else "لم تقيّمه"
    )

    caption = (
        f"🎬 <b>{display_name}</b>\n\n"
        f"📅 السنة: {year}\n"
        f"🎭 النوع: {media_label(media_type)}\n"
        f"🎞 التصنيف: {esc(genres)}\n"
        f"⏱ المدة: {esc(duration)}\n"
        f"🎬 المخرج: {esc(director)}\n"
        f"👥 الممثلون: {esc(cast_names)}\n\n"
        f"⭐ TMDB: {rating:.1f}/10\n"
        f"⭐ IMDb: {esc(imdb_rating)}\n"
        f"⭐ Letterboxd: {esc(letterboxd_rating)}\n"
        f"👥 المصوتون: {votes:,}\n"
        f"⭐ تقييمك: {user_rating_text}\n\n"
        f"📝 <b>القصة:</b>\n{esc(overview)}"
    )

    buttons = [
        [
            {"text": "📌 أريد مشاهدته", "callback_data": f"save:want:{media_type}:{item_id}"},
            {"text": "✅ شاهدته", "callback_data": f"save:watched:{media_type}:{item_id}"}
        ],
        [
            {"text": "❤️ المفضلة", "callback_data": f"save:fav:{media_type}:{item_id}"},
            {"text": "⭐ قيّم العمل", "callback_data": f"rating:{media_type}:{item_id}"}
        ],
        [
            {"text": "📝 اكتب مراجعة", "callback_data": f"review:{media_type}:{item_id}"},
            {"text": "🎯 أعمال مشابهة", "callback_data": f"similar:{media_type}:{item_id}"}
        ]
    ]

    # زر مشاهدة يظهر لكل عمل.
    # إذا لم يوجد رابط، يظهر تنبيه بعد الضغط عليه.

    if media_type == "movie":
        watch_url = find_movie_url(title, year)

        if watch_url:
            buttons.append([{
                "text": "▶️ مشاهدة الفيلم",
                "url": watch_url
            }])
        else:
            buttons.append([{
                "text": "▶️ مشاهدة الفيلم",
                "callback_data": f"watch:movie:{item_id}"
            }])

    elif media_type == "tv":
        watch_url = find_series_url(title)

        if watch_url:
            buttons.append([{
                "text": "▶️ مشاهدة المسلسل",
                "url": watch_url
            }])
        else:
            buttons.append([{
                "text": "▶️ مشاهدة المسلسل",
                "callback_data": f"watch:tv:{item_id}"
            }])

    videos = details.get("videos", {}).get("results", [])

    trailer = next(
        (
            video for video in videos
            if video.get("site") == "YouTube"
            and video.get("type") == "Trailer"
        ),
        None
    )

    if trailer:
        trailer_url = "https://www.youtube.com/watch?v=" + trailer["key"]

        buttons.append([{
            "text": "▶️ مشاهدة التريلر",
            "url": trailer_url
        }])

    if media_type == "movie":
        release_date = details.get("release_date")
    else:
        release_date = details.get("first_air_date")

    if release_date and release_date >= date.today().isoformat():
        buttons.append([{
            "text": "🔔 ذكّرني بالإصدار",
            "callback_data": f"remind:{media_type}:{item_id}"
        }])

    # أزرار إضافية: المنصات، الطاقم، التتبع، التقييم والمراجعة
    buttons.append([
        {
            "text": "📺 أين أشاهده؟",
            "callback_data": f"prov:{media_type}:{item_id}:{origin}:{page}"
        },
        {
            "text": "👥 الطاقم",
            "callback_data": f"cast:{media_type}:{item_id}:{origin}:{page}"
        }
    ])

    if media_type == "tv":
        buttons.append([{
            "text": "📍 تتبع المسلسل",
            "callback_data": f"track:{item_id}"
        }])

    share = share_button(media_type, item_id, title)

    if share:
        buttons.append([share])

    if user_rating and (
        user_rating["rating"]
        or (user_rating["review"] or "").strip()
    ):
        buttons.append([{
            "text": "📖 تقييمي ومراجعتي",
            "callback_data": f"myrev:{media_type}:{item_id}"
        }])

    if origin == "top":
        back_data = f"top:{media_type}:{page}"
        back_text = "⬅️ رجوع للقائمة"
    elif origin == "exclusive":
        back_data = f"exclusive:{media_type}:recent"
        back_text = "⬅️ رجوع للحصري"
    elif origin == "list":
        back_data = "watchmenu"
        back_text = "⬅️ رجوع لقائمتي"
    elif origin == "similar":
        back_data = "recommendmenu"
        back_text = "⬅️ رجوع"
    elif origin == "upcoming":
        back_data = f"upcoming:{media_type}"
        back_text = "⬅️ رجوع للإصدارات"
    elif origin == "doomsday":
        back_data = "doomsday_menu"
        back_text = "⬅️ رجوع للطريق إلى Doomsday"
    elif origin.startswith("col_"):
        back_data = f"col:{origin[4:]}:{page}"
        back_text = "⬅️ رجوع للسلسلة"
    elif origin == "night":
        back_data = "night:start"
        back_text = "⬅️ اقتراح جديد"
    elif origin.startswith("gb") and origin[2:].isdigit():
        back_data = f"gb:l:{media_type}:{origin[2:]}:{page}"
        back_text = "⬅️ رجوع للقائمة"
    elif origin.startswith("dc") and origin[2:].isdigit():
        back_data = f"dc:l:{origin[2:]}:{page}"
        back_text = "⬅️ رجوع للقائمة"
    elif origin in ("daily", "recfor"):
        back_data = "recommendmenu"
        back_text = "⬅️ رجوع"
    elif origin == "person":
        back_data = f"person:{page}:n:0"
        back_text = "⬅️ رجوع للشخص"
    else:
        back_data = "back_search"
        back_text = "⬅️ رجوع للنتائج"

    buttons.append([
        {"text": back_text, "callback_data": back_data},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    poster = get_poster(
        media_type,
        item_id,
        details.get("poster_path")
    )

    keyboard = {"inline_keyboard": buttons}

    if poster:
        send_photo(chat_id, poster, caption, keyboard)
    else:
        send_message(chat_id, caption, keyboard)

# ==================================================
# EXTRA FEATURES (v3)
# ==================================================

import re
import random
from collections import Counter

# معرّفات الأدمن (أرقام تيليجرام) مفصولة بفاصلة في متغير البيئة ADMIN_IDS
ADMIN_IDS = set()

for _part in os.getenv("ADMIN_IDS", "").replace(" ", "").split(","):
    if _part.lstrip("-").isdigit():
        ADMIN_IDS.add(int(_part))


def is_admin(chat_id):
    return chat_id in ADMIN_IDS


def valid_media(media_type):
    return media_type in ("movie", "tv")


def norm_title(value):
    return "".join(ch for ch in str(value or "").lower() if ch.isalnum())


def init_extra_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS custom_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT,
                title TEXT,
                year TEXT DEFAULT '',
                url TEXT,
                UNIQUE(kind, title, year)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS published_work_posts (
                media_type TEXT NOT NULL,
                item_id INTEGER NOT NULL,
                channel_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'publishing',
                message_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(media_type, item_id, channel_id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS series_progress (
                user_id INTEGER,
                tv_id INTEGER,
                season INTEGER,
                episode INTEGER,
                PRIMARY KEY(user_id, tv_id)
            )
        """)
        
        con.execute("""
            CREATE TABLE IF NOT EXISTS admin_world_announcements (
                media_type TEXT NOT NULL,
                title_norm TEXT NOT NULL,
                year TEXT DEFAULT '',
                world_key TEXT DEFAULT '',
                tmdb_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(media_type, title_norm, year)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS admin_world_selection (
                admin_id INTEGER NOT NULL,
                world_key TEXT NOT NULL,
                item_index INTEGER NOT NULL,
                PRIMARY KEY(admin_id, world_key, item_index)
            )
        """)


init_extra_db()

GENRE_AR = {
    "Action": "أكشن",
    "Adventure": "مغامرة",
    "Animation": "أنيميشن",
    "Comedy": "كوميدي",
    "Crime": "جريمة",
    "Documentary": "وثائقي",
    "Drama": "دراما",
    "Family": "عائلي",
    "Fantasy": "فانتازيا",
    "History": "تاريخي",
    "Horror": "رعب",
    "Music": "موسيقي",
    "Mystery": "غموض",
    "Romance": "رومانسي",
    "Science Fiction": "خيال علمي",
    "Thriller": "إثارة",
    "War": "حرب",
    "Western": "ويسترن",
    "Action & Adventure": "أكشن ومغامرة",
    "Sci-Fi & Fantasy": "خيال علمي وفانتازيا",
    "Kids": "أطفال",
}

# ==================================================
# WATCH LINKS: ALTERNATIVE NAMES + ADMIN LINKS
# ==================================================

# أسماء بديلة قد يستخدمها TMDB لنفس المسلسل (الاسم البديل ← الاسم في القاموس)
SERIES_ALT_NAMES = {
    "Marvel's Agents of S.H.I.E.L.D.": "Agents of S.H.I.E.L.D.",
    "Marvel's Jessica Jones": "Jessica Jones",
    "Marvel's Luke Cage": "Luke Cage",
    "Marvel's The Punisher": "The Punisher",
    "Marvel's Agent Carter": "Agent Carter",
    "Marvel's Inhumans": "Inhumans",
}


def get_custom_link(kind, title, year=""):
    wanted = norm_title(title)

    with db() as con:
        rows = con.execute(
            "SELECT title, year, url FROM custom_links WHERE kind=?",
            (kind,)
        ).fetchall()

    for row in rows:
        if norm_title(row["title"]) != wanted:
            continue

        if kind == "movie" and str(row["year"] or "") != str(year or ""):
            continue

        return row["url"]

    return None


def find_movie_url(title, year):
    url = MOVIE_WATCH_CHANNELS.get((title, year))

    if url:
        return url

    wanted = norm_title(title)

    for (name, movie_year), link in MOVIE_WATCH_CHANNELS.items():
        if norm_title(name) == wanted and str(movie_year) == str(year):
            return link

    return get_custom_link("movie", title, year)


def find_series_url(title):
    url = SERIES_WATCH_CHANNELS.get(title)

    if url:
        return url

    canonical = SERIES_ALT_NAMES.get(title)

    if canonical and canonical in SERIES_WATCH_CHANNELS:
        return SERIES_WATCH_CHANNELS[canonical]

    wanted = norm_title(title)

    for name, link in SERIES_WATCH_CHANNELS.items():
        if norm_title(name) == wanted:
            return link

    return get_custom_link("tv", title, "")


# ==================================================
# ADMIN PANEL
# ==================================================

ADMIN_HELP = (
    "➕ <b>إضافة روابط مشاهدة</b>\n\n"
    "أرسل كل رابط في سطر مستقل بهذا الشكل:\n\n"
    "مسلسل:\n"
    "Severance | https://t.me/xxxx\n\n"
    "فيلم (مع السنة بين قوسين):\n"
    "The Black Hole (2008) | https://t.me/xxxx\n\n"
    "بدل الرابط تقدر تكتب يوزر القناة مباشرة:\n"
    "Severance | @channel_name\n\n"
    "اكتب اسم العمل بالإنجليزي كما يظهر في TMDB.\n"
    "تقدر ترسل عدة أسطر في رسالة واحدة."
)


def show_admin_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    with db() as con:
        row = con.execute("SELECT COUNT(*) AS n FROM custom_links").fetchone()

    count = row["n"] if row else 0

    send_message(
        chat_id,
        "🛠 <b>لوحة الأدمن</b>\n\n"
        f"الروابط المضافة من هنا: {count}",
        {"inline_keyboard": [
            [{"text": "📊 إحصائيات البوت", "callback_data": "admin:stats"}],
            [{"text": "📢 إرسال إعلان", "callback_data": "admin:bc"}],
            [{"text": "💾 نسخة احتياطية الآن", "callback_data": "admin:backup"}],
            [{"text": "📥 الرسائل والاقتراحات", "callback_data": "admin:fb"}],
            [{"text": "🕒 الإعلانات المجدولة", "callback_data": "admin:schl"}],
            [{"text": "🧾 سجل الأخطاء", "callback_data": "admin:errors"}],
            [{"text": "🧹 تنظيف البيانات القديمة", "callback_data": "admin:cleanup"}],
            [{"text": "➕ إضافة روابط مشاهدة", "callback_data": "admin:add"}],
            [{"text": "📣 إعلام فيلم/مسلسل 🔥", "callback_data": "admin:announce"}],
            [{"text": "🌍 إعلام إضافة عالم", "callback_data": "admin:worlds"}],
            [{"text": "📋 الروابط المضافة", "callback_data": "admin:list:0"}],
            [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
        ]}
    )


def normalize_telegram_link(value):
    """يقبل @username أو t.me/xxx أو https://t.me/xxx ويرجع رابط https كامل (أو None)."""
    value = str(value or "").strip().strip("<>").strip()

    if not value or " " in value or "\n" in value:
        return None

    if re.fullmatch(r"@[A-Za-z][A-Za-z0-9_]{4,31}", value):
        return "https://t.me/" + value[1:]

    for prefix in ("t.me/", "telegram.me/"):
        if value.lower().startswith(prefix):
            value = "https://" + value

    match = re.fullmatch(
        r"https://(t|telegram)\.me/([A-Za-z0-9_+\-]{3,64}(?:/[0-9]+)?)",
        value,
        re.IGNORECASE
    )

    if match:
        return f"https://{match.group(1).lower()}.me/{match.group(2)}"

    return None


def parse_admin_lines(text):
    entries = []
    errors = []

    for raw in text.splitlines():
        line = raw.strip()

        if not line:
            continue

        if "|" not in line:
            errors.append(f"سطر بدون علامة |: {line[:40]}")
            continue

        name_part, url = line.rsplit("|", 1)
        name_part = name_part.strip()
        url = url.strip()

        if not name_part:
            errors.append(f"اسم العمل فاضي: {line[:40]}")
            continue

        url = normalize_telegram_link(url)

        if not url:
            errors.append(
                f"الرابط لازم يكون @username أو https://t.me/... : {line[:40]}"
            )
            continue

        kind = "tv"
        year = ""

        match = re.match(r"^(.*)\((\d{4})\)\s*$", name_part)

        if match and match.group(1).strip():
            kind = "movie"
            name_part = match.group(1).strip()
            year = match.group(2)

        entries.append((kind, name_part, year, url))

    return entries, errors


def tmdb_title_check(kind, title, year):
    params = {"query": title, "include_adult": "false", "page": 1}

    if year:
        params["year" if kind == "movie" else "first_air_date_year"] = year

    result = tmdb(f"/search/{kind}", params)
    results = result.get("results", [])

    if not results:
        return None

    return get_title(results[0], kind)


def publish_work_to_channel(kind, title, year=""):
    """Publish a newly added watch link as a TMDB-backed poster post."""
    channel_id = (PUBLISH_CHANNEL_ID or "").strip()
    if not channel_id:
        return "disabled"

    params = {"query": title, "include_adult": "false", "page": 1}
    if year:
        params["year" if kind == "movie" else "first_air_date_year"] = year

    search = tmdb(f"/search/{kind}", params)
    results = search.get("results", [])
    if not results:
        return "not_found"

    wanted = norm_title(title)
    selected = None
    for item in results:
        candidate_title = get_title(item, kind)
        candidate_year = get_year(item, kind)
        if norm_title(candidate_title) == wanted and (not year or candidate_year == str(year)):
            selected = item
            break
    if selected is None:
        # Avoid publishing a possibly incorrect match.
        return "not_found"

    item_id = int(selected["id"])
    with db() as con:
        try:
            con.execute("""
                INSERT INTO published_work_posts(media_type, item_id, channel_id, status)
                VALUES (?, ?, ?, 'publishing')
            """, (kind, item_id, channel_id))
        except sqlite3.IntegrityError:
            return "already_published"

    try:
        details = tmdb(
            f"/{kind}/{item_id}",
            {"append_to_response": "external_ids,credits"}
        )
        if not details or not details.get("id"):
            with db() as con:
                con.execute("DELETE FROM published_work_posts WHERE media_type=? AND item_id=? AND channel_id=? AND status='publishing'", (kind, item_id, channel_id))
            return "tmdb_error"

        localized = tmdb(f"/{kind}/{item_id}", language="ar-SA")
        title_en = get_title(details, kind)
        title_ar = get_title(localized, kind) if localized else ""
        if not title_ar or title_ar == title_en:
            title_ar = arabic_title(title_en)
        if not title_ar or title_ar == "غير متوفر":
            title_ar = title_en

        release_year = get_year(details, kind)
        genres = ", ".join(g.get("name", "") for g in details.get("genres", []) if g.get("name")) or "غير متوفر"
        credits = details.get("credits", {})
        cast = ", ".join(x.get("name", "") for x in credits.get("cast", [])[:5] if x.get("name")) or "غير متوفر"

        director = "غير متوفر"
        if kind == "movie":
            director = next((x.get("name") for x in credits.get("crew", []) if x.get("job") == "Director" and x.get("name")), "غير متوفر")
        else:
            creators = details.get("created_by", [])
            director = ", ".join(x.get("name", "") for x in creators[:3] if x.get("name")) or "غير متوفر"

        if kind == "movie":
            runtime = details.get("runtime")
            duration = f"{runtime} دقيقة" if runtime else "غير متوفر"
        else:
            seasons = details.get("number_of_seasons")
            episodes = details.get("number_of_episodes")
            duration = f"{seasons or '?'} مواسم · {episodes or '?'} حلقة"

        tmdb_rating = float(details.get("vote_average") or 0)
        votes = int(details.get("vote_count") or 0)
        imdb_id = (details.get("external_ids") or {}).get("imdb_id")
        imdb_rating = get_imdb_rating(imdb_id)
        overview = (details.get("overview") or "لا توجد قصة متاحة.").strip()
        poster = get_poster(kind, item_id, details.get("poster_path"))
        if not poster:
            with db() as con:
                con.execute("DELETE FROM published_work_posts WHERE media_type=? AND item_id=? AND channel_id=? AND status='publishing'", (kind, item_id, channel_id))
            return "no_poster"

        caption_head = (
            f"🎬 <b>{esc(title_ar)}</b>\n\n"
            f"🎬 <b>{esc(title_en)}</b>\n\n"
            f"📅 السنة: {esc(release_year)}\n"
            f"🎭 النوع: {media_label(kind)}\n"
            f"🎞 التصنيف: {esc(genres)}\n"
            f"⏱ المدة: {esc(duration)}\n"
            f"🎬 المخرج: {esc(director)}\n"
            f"👥 الممثلون: {esc(cast)}\n\n"
            f"⭐ TMDB: {tmdb_rating:.1f}/10\n"
            f"⭐ IMDb: {esc(imdb_rating)}\n"
            f"👥 المصوتون: {votes:,}\n\n"
            f"📝 <b>القصة:</b>\n"
        )
        footer = "\n\nللمشاهدة ~ @CinemaWatchksa_bot"
        # Telegram photo captions are limited to 1024 characters.
        available = max(0, 1024 - len(caption_head) - len(footer))
        story = overview[:available]
        if len(overview) > available and available > 1:
            story = story[:-1] + "…"
        caption = caption_head + esc(story) + footer
        markup = {"inline_keyboard": [[{
            "text": "🍿 للمشاهدة عبر البوت",
            "url": "https://t.me/CinemaWatchksa_bot"
        }]]}
        result = telegram("sendPhoto", {
            "chat_id": channel_id,
            "photo": poster,
            "caption": caption,
            "parse_mode": "HTML",
            "reply_markup": markup
        })
        if not result.get("ok"):
            with db() as con:
                con.execute("DELETE FROM published_work_posts WHERE media_type=? AND item_id=? AND channel_id=? AND status='publishing'", (kind, item_id, channel_id))
            return "send_failed"

        message_id = (result.get("result") or {}).get("message_id")
        with db() as con:
            con.execute("""
                UPDATE published_work_posts SET status='published', message_id=?
                WHERE media_type=? AND item_id=? AND channel_id=?
            """, (message_id, kind, item_id, channel_id))
        return "published"
    except Exception as exc:
        report_error("channel_publish", exc)
        with db() as con:
            con.execute("DELETE FROM published_work_posts WHERE media_type=? AND item_id=? AND channel_id=? AND status='publishing'", (kind, item_id, channel_id))
        return "publish_error"


def process_admin_links(chat_id, text):
    entries, errors = parse_admin_lines(text)

    if not entries:
        send_message(
            chat_id,
            "ما قدرت أقرأ أي سطر صحيح.\n\n" + ADMIN_HELP,
            {"inline_keyboard": [[
                {"text": "❌ إلغاء", "callback_data": "admin:menu"}
            ]]}
        )
        return

    PENDING_ACTION.pop(chat_id, None)

    lines = []

    for kind, title, year, url in entries[:25]:
        label = title + (f" ({year})" if year else "")

        existing = (
            find_movie_url(title, year)
            if kind == "movie"
            else find_series_url(title)
        )

        if existing:
            lines.append(f"⏭ {esc(label)} — موجود مسبقًا، ما تغيّر")
            continue

        try:
            with db() as con:
                con.execute("""
                    INSERT INTO custom_links(kind, title, year, url)
                    VALUES (?, ?, ?, ?)
                """, (kind, title, year, url))
        except sqlite3.IntegrityError:
            lines.append(f"⏭ {esc(label)} — موجود مسبقًا، ما تغيّر")
            continue

        match = tmdb_title_check(kind, title, year)
        publish_status = publish_work_to_channel(kind, title, year)

        if match is None:
            lines.append(
                f"✅ {esc(label)} — أضيف\n"
                "⚠️ ما لقيته في TMDB، تأكد من كتابة الاسم"
            )
        elif norm_title(match) != norm_title(title):
            lines.append(
                f"✅ {esc(label)} — أضيف\n"
                f"⚠️ أقرب نتيجة في TMDB: {esc(match)} (لو الاسم يختلف، "
                "احذف الرابط وأضفه بالاسم الصحيح)"
            )
        else:
            lines.append(f"✅ {esc(label)} — أضيف وتطابق مع TMDB")

        if publish_status == "published":
            lines.append("📣 تم نشر بطاقة العمل في القناة")
        elif publish_status == "already_published":
            lines.append("⏭ سبق نشر هذا العمل في القناة")
        elif publish_status not in ("disabled",):
            lines.append("⚠️ لم يتم نشر البطاقة تلقائيًا؛ تحقق من تطابق العمل وصلاحية البوت في القناة")

    if len(entries) > 25:
        lines.append("\n⚠️ تمت معالجة أول 25 سطر فقط، أرسل الباقي في رسالة ثانية.")

    for error in errors[:10]:
        lines.append(f"❌ {esc(error)}")

    schedule_backup(20)

    clear_screen(chat_id)

    send_message(
        chat_id,
        ("📋 <b>نتيجة الإضافة</b>\n\n" + "\n".join(lines))[:3900],
        {"inline_keyboard": [
            [{"text": "➕ إضافة المزيد", "callback_data": "admin:add"}],
            [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
        ]}
    )


def show_admin_links(chat_id, page=0):
    if not is_admin(chat_id):
        return

    per_page = 20
    page = max(0, int(page or 0))

    with db() as con:
        total = con.execute(
            "SELECT COUNT(*) AS n FROM custom_links"
        ).fetchone()["n"]

        total_pages = max(1, (total + per_page - 1) // per_page)
        page = min(page, total_pages - 1)

        rows = con.execute("""
            SELECT id, kind, title, year
            FROM custom_links
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """, (per_page, page * per_page)).fetchall()

    buttons = []
    for row in rows:
        icon = "🎬" if row["kind"] == "movie" else "📺"
        year = f" ({row['year']})" if row["year"] else ""
        buttons.append([{
            "text": f"🗑 {icon} {row['title'][:32]}{year}"[:60],
            "callback_data": f"admin:del:{row['id']}:{page}"
        }])

    navigation = []
    if page > 0:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"admin:list:{page - 1}"
        })
    if page < total_pages - 1:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"admin:list:{page + 1}"
        })
    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    clear_screen(chat_id)
    body = (
        f"📋 <b>كل روابط الأعمال المضافة</b>\n\n"
        f"الإجمالي: {total}\n"
        f"الصفحة: {page + 1} من {total_pages}\n\n"
        "اضغط على العمل لحذف رابطه:"
        if rows else
        "ما فيه روابط مضافة من لوحة الأدمن حتى الآن."
    )
    send_message(chat_id, body, {"inline_keyboard": buttons})


def _record_admin_world_announcement(kind, title, year="", world_key="", tmdb_id=None):
    """Persist an announced work so world completion survives restarts."""
    with db() as con:
        con.execute("""
            INSERT OR IGNORE INTO admin_world_announcements
                (media_type, title_norm, year, world_key, tmdb_id)
            VALUES (?, ?, ?, ?, ?)
        """, (kind, norm_title(title), str(year or ""), str(world_key or ""), tmdb_id))


def _find_tmdb_item_id(kind, title, year=""):
    params = {"query": title, "include_adult": "false", "page": 1}
    if year:
        params["year" if kind == "movie" else "first_air_date_year"] = year
    result = tmdb(f"/search/{kind}", params) or {}
    wanted = norm_title(title)
    for item in result.get("results", []):
        if norm_title(get_title(item, kind)) == wanted:
            found_year = get_year(item, kind)
            if not year or str(found_year) == str(year):
                return int(item["id"])
    return None


def show_admin_announce_prompt(chat_id):
    PENDING_ACTION[chat_id] = {"type": "admin_announce"}
    SEARCH_MODE[chat_id] = False
    clear_screen(chat_id)
    send_message(
        chat_id,
        "📣 <b>إعلام فيلم أو مسلسل</b>\\n\\n"
        "أرسل النوع ثم الاسم، والسنة اختيارية:\\n\\n"
        "<code>فيلم: Clayface (2026)</code>\\n"
        "<code>مسلسل: Hannibal (2013)</code>\\n\\n"
        "سيتم نشر بطاقة TMDB في القناة، بدون إضافة رابط مشاهدة وهمي.",
        {"inline_keyboard": [[
            {"text": "❌ إلغاء", "callback_data": "admin:menu"}
        ]]}
    )


def process_admin_announcement(chat_id, text):
    match = re.fullmatch(
        r"\s*(فيلم|مسلسل)\s*:\s*(.+?)\s*",
        str(text or ""),
        re.IGNORECASE
    )
    if not match:
        send_message(
            chat_id,
            "❌ الصيغة غير صحيحة.\\n"
            "مثال: <code>فيلم: Clayface (2026)</code>"
        )
        return

    kind = "movie" if match.group(1) == "فيلم" else "tv"
    title = match.group(2).strip()
    year_match = re.search(r"\((19\d{2}|20\d{2})\)\s*$", title)
    year = year_match.group(1) if year_match else ""
    if year_match:
        title = title[:year_match.start()].strip()

    if not title or len(title) > 150:
        send_message(chat_id, "❌ اسم العمل غير صالح.")
        return

    send_message(chat_id, "⏳ أبحث عن العمل في TMDB وأجهز بطاقة الإعلان...")
    result = publish_work_to_channel(kind, title, year)

    messages = {
        "published": "✅ تم نشر بطاقة العمل في القناة.",
        "already_published": "⏭ هذا العمل سبق نشره في القناة.",
        "disabled": "❌ النشر غير مفعّل. تحقق من PUBLISH_CHANNEL_ID.",
        "not_found": "❌ لم أجد تطابقًا مطابقًا للاسم والسنة في TMDB.",
        "tmdb_error": "❌ تعذر جلب تفاصيل العمل من TMDB.",
        "no_poster": "❌ لا يوجد بوستر متاح لهذا العمل.",
        "publish_error": "❌ فشل نشر البطاقة. راجع سجل الأخطاء."
    }
    if result in ("published", "already_published"):
        item_id = _find_tmdb_item_id(kind, title, year)
        _record_admin_world_announcement(kind, title, year, "", item_id)
    send_message(chat_id, messages.get(result, "❌ لم تكتمل عملية النشر."))


def _world_item_is_present(world_key, item):
    label, kind, search_title, year = item
    candidates = {norm_title(label), norm_title(search_title)}
    with db() as con:
        rows = con.execute("""
            SELECT title, year FROM custom_links
            WHERE kind=? AND (year=? OR year='' OR ?='')
        """, (kind, str(year or ""), str(year or ""))).fetchall()
        for row in rows:
            if norm_title(row["title"]) in candidates:
                return True

        for candidate in candidates:
            row = con.execute("""
                SELECT 1 FROM admin_world_announcements
                WHERE media_type=? AND title_norm=? AND (year=? OR year='')
                LIMIT 1
            """, (kind, candidate, str(year or ""))).fetchone()
            if row:
                return True
    return False


def _world_selection(chat_id, world_key):
    with db() as con:
        rows = con.execute("""
            SELECT item_index FROM admin_world_selection
            WHERE admin_id=? AND world_key=?
            ORDER BY item_index
        """, (int(chat_id), world_key)).fetchall()
    return {int(row["item_index"]) for row in rows}


def show_admin_worlds(chat_id):
    if not is_admin(chat_id):
        return
    clear_screen(chat_id)
    buttons = [
        [{"text": coll["name"], "callback_data": f"admin:world:{key}:0"}]
        for key, coll in COLLECTIONS.items()
    ]
    buttons.append([{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}])
    send_message(
        chat_id,
        "🌍 <b>مكتب العوالم</b>\\n\\n"
        "اختر عالمًا لفحص الأعمال الموجودة والناقصة. "
        "هذه اللوحة خاصة بالأدمن فقط.",
        {"inline_keyboard": buttons}
    )


def show_admin_world(chat_id, world_key, page=0):
    if not is_admin(chat_id):
        return
    coll = COLLECTIONS.get(world_key)
    if not coll:
        show_admin_worlds(chat_id)
        return

    items = coll["items"]
    per_page = 10
    total_pages = max(1, (len(items) + per_page - 1) // per_page)
    page = max(0, min(int(page or 0), total_pages - 1))
    selected = _world_selection(chat_id, world_key)

    present = [i for i, item in enumerate(items) if _world_item_is_present(world_key, item)]
    missing = [i for i in range(len(items)) if i not in set(present)]
    buttons = []

    for idx in range(page * per_page, min((page + 1) * per_page, len(items))):
        label, kind, search_title, year = items[idx]
        year_text = f" ({year})" if year else ""
        if idx in present:
            prefix = "✅"
            text = f"{prefix} {label}{year_text} — موجود"
        else:
            prefix = "☑️" if idx in selected else "⬜"
            text = f"{prefix} {label}{year_text}"
        buttons.append([{
            "text": text[:60],
            "callback_data": f"admin:worldtoggle:{world_key}:{idx}:{page}"
        }])

    nav = []
    if page:
        nav.append({"text": "⬅️ السابق", "callback_data": f"admin:world:{world_key}:{page-1}"})
    if page < total_pages - 1:
        nav.append({"text": "التالي ➡️", "callback_data": f"admin:world:{world_key}:{page+1}"})
    if nav:
        buttons.append(nav)

    buttons.append([{
        "text": f"📣 إعلان المحدد ({len(selected)})",
        "callback_data": f"admin:worldpublish:{world_key}"
    }])
    buttons.append([
        {"text": "⬅️ العوالم", "callback_data": "admin:worlds"},
        {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
    ])

    percent = round((len(present) / max(1, len(items))) * 100)
    clear_screen(chat_id)
    send_message(
        chat_id,
        f"{coll['name']}\\n\\n"
        f"📚 إجمالي الأعمال في القائمة: {len(items)}\\n"
        f"✅ الموجودة/المعلن عنها: {len(present)}\\n"
        f"⏳ المتبقية: {len(missing)}\\n"
        f"📊 الاكتمال: {percent}%\\n"
        f"☑️ المحدد للإعلان: {len(selected)}\\n\\n"
        f"الصفحة {page + 1} من {total_pages}. اضغط على العمل الناقص لتحديده أو إلغاء تحديده.",
        {"inline_keyboard": buttons}
    )


def toggle_admin_world_item(chat_id, world_key, index, page):
    coll = COLLECTIONS.get(world_key)
    if not coll or index < 0 or index >= len(coll["items"]):
        show_admin_world(chat_id, world_key, page)
        return
    if _world_item_is_present(world_key, coll["items"][index]):
        show_admin_world(chat_id, world_key, page)
        return

    with db() as con:
        exists = con.execute("""
            SELECT 1 FROM admin_world_selection
            WHERE admin_id=? AND world_key=? AND item_index=?
        """, (int(chat_id), world_key, index)).fetchone()
        if exists:
            con.execute("""
                DELETE FROM admin_world_selection
                WHERE admin_id=? AND world_key=? AND item_index=?
            """, (int(chat_id), world_key, index))
        else:
            con.execute("""
                INSERT OR IGNORE INTO admin_world_selection(admin_id, world_key, item_index)
                VALUES (?, ?, ?)
            """, (int(chat_id), world_key, index))
    show_admin_world(chat_id, world_key, page)


def publish_admin_world_selection(chat_id, world_key):
    coll = COLLECTIONS.get(world_key)
    if not coll:
        show_admin_worlds(chat_id)
        return

    selected = sorted(_world_selection(chat_id, world_key))
    if not selected:
        send_message(chat_id, "حدد عملًا ناقصًا واحدًا على الأقل أولًا.")
        return

    send_message(chat_id, f"⏳ بدأت نشر {len(selected)} عملًا محددًا من {coll['name']}...")
    results = {"published": 0, "already_published": 0, "failed": 0}
    completed = []

    for index in selected:
        if index < 0 or index >= len(coll["items"]):
            continue
        label, kind, search_title, year = coll["items"][index]
        if _world_item_is_present(world_key, coll["items"][index]):
            completed.append(index)
            continue

        status = publish_work_to_channel(kind, search_title, year)
        if status in ("published", "already_published"):
            tmdb_id = _find_tmdb_item_id(kind, search_title, year)
            _record_admin_world_announcement(kind, search_title, year, world_key, tmdb_id)
            results[status] += 1
            completed.append(index)
        else:
            results["failed"] += 1

    with db() as con:
        for index in completed:
            con.execute("""
                DELETE FROM admin_world_selection
                WHERE admin_id=? AND world_key=? AND item_index=?
            """, (int(chat_id), world_key, index))

    send_message(
        chat_id,
        "📣 <b>نتيجة إعلان العالم</b>\\n\\n"
        f"✅ نُشر الآن: {results['published']}\\n"
        f"⏭ سبق نشره: {results['already_published']}\\n"
        f"❌ تعذر نشره: {results['failed']}",
        {"inline_keyboard": [[
            {"text": "🌍 العودة للعالم", "callback_data": f"admin:world:{world_key}:0"}
        ], [
            {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
        ]]}
    )


def handle_admin_callback(chat_id, parts):
    if not is_admin(chat_id):
        send_message(chat_id, "هذه الميزة للأدمن فقط.")
        return

    action = parts[1] if len(parts) > 1 else "menu"

    if handle_admin_more(chat_id, action, parts):
        return

    if action == "menu":
        show_admin_menu(chat_id)
        return

    if action == "announce":
        show_admin_announce_prompt(chat_id)
        return

    if action == "worlds":
        show_admin_worlds(chat_id)
        return

    if action == "world" and len(parts) >= 4:
        page = int(parts[3]) if parts[3].isdigit() else 0
        show_admin_world(chat_id, parts[2], page)
        return

    if action == "worldtoggle" and len(parts) == 5:
        if parts[3].isdigit() and parts[4].isdigit():
            toggle_admin_world_item(chat_id, parts[2], int(parts[3]), int(parts[4]))
        return

    if action == "worldpublish" and len(parts) == 3:
        coll = COLLECTIONS.get(parts[2])
        selected = sorted(_world_selection(chat_id, parts[2]))
        if not coll or not selected:
            send_message(chat_id, "ما فيه أعمال محددة للنشر.")
            return
        names = [
            coll["items"][i][0]
            for i in selected
            if 0 <= i < len(coll["items"])
        ]
        clear_screen(chat_id)
        send_message(
            chat_id,
            "⚠️ <b>تأكيد نشر العالم</b>\n\n"
            f"سيتم نشر {len(names)} عملًا في القناة:\n"
            + "\n".join(f"• {esc(name)}" for name in names[:25])
            + ("\n… وبقية الأعمال المحددة." if len(names) > 25 else "")
            + "\n\nهل تؤكد النشر؟",
            {"inline_keyboard": [
                [{"text": "✅ تأكيد النشر", "callback_data": f"admin:worldconfirm:{parts[2]}"}],
                [{"text": "↩️ رجوع", "callback_data": f"admin:world:{parts[2]}:0"}],
                [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
            ]}
        )
        return

    if action == "worldconfirm" and len(parts) == 3:
        publish_admin_world_selection(chat_id, parts[2])
        return

    if action == "add":
        PENDING_ACTION[chat_id] = {"type": "admin_add"}
        SEARCH_MODE[chat_id] = False
        clear_screen(chat_id)

        send_message(
            chat_id,
            ADMIN_HELP,
            {"inline_keyboard": [[
                {"text": "❌ إلغاء", "callback_data": "admin:menu"}
            ]]}
        )
        return

    if action == "list":
        page = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 0
        show_admin_links(chat_id, page)
        return

    if action == "del" and len(parts) in (3, 4) and parts[2].isdigit():
        page = int(parts[3]) if len(parts) == 4 and parts[3].isdigit() else 0
        with db() as con:
            con.execute(
                "DELETE FROM custom_links WHERE id=?",
                (int(parts[2]),)
            )

        schedule_backup(20)
        show_admin_links(chat_id, page)
        return

# ==================================================
# READY-MADE COLLECTIONS
# ==================================================

# كل عنصر: (الاسم المعروض، النوع، اسم البحث في TMDB، السنة)
COLLECTIONS = {
    "mcu": {
        "name": "🦸 MCU — الأفلام (ترتيب الإصدار)",
        "items": [
            ("Iron Man", "movie", "Iron Man", "2008"),
            ("The Incredible Hulk", "movie", "The Incredible Hulk", "2008"),
            ("Iron Man 2", "movie", "Iron Man 2", "2010"),
            ("Thor", "movie", "Thor", "2011"),
            ("Captain America: The First Avenger", "movie",
             "Captain America: The First Avenger", "2011"),
            ("The Avengers", "movie", "The Avengers", "2012"),
            ("Iron Man 3", "movie", "Iron Man 3", "2013"),
            ("Thor: The Dark World", "movie", "Thor: The Dark World", "2013"),
            ("Captain America: The Winter Soldier", "movie",
             "Captain America: The Winter Soldier", "2014"),
            ("Guardians of the Galaxy", "movie", "Guardians of the Galaxy", "2014"),
            ("Avengers: Age of Ultron", "movie", "Avengers: Age of Ultron", "2015"),
            ("Ant-Man", "movie", "Ant-Man", "2015"),
            ("Captain America: Civil War", "movie", "Captain America: Civil War", "2016"),
            ("Doctor Strange", "movie", "Doctor Strange", "2016"),
            ("Guardians of the Galaxy Vol. 2", "movie",
             "Guardians of the Galaxy Vol. 2", "2017"),
            ("Spider-Man: Homecoming", "movie", "Spider-Man: Homecoming", "2017"),
            ("Thor: Ragnarok", "movie", "Thor: Ragnarok", "2017"),
            ("Black Panther", "movie", "Black Panther", "2018"),
            ("Avengers: Infinity War", "movie", "Avengers: Infinity War", "2018"),
            ("Ant-Man and the Wasp", "movie", "Ant-Man and the Wasp", "2018"),
            ("Captain Marvel", "movie", "Captain Marvel", "2019"),
            ("Avengers: Endgame", "movie", "Avengers: Endgame", "2019"),
            ("Spider-Man: Far From Home", "movie", "Spider-Man: Far From Home", "2019"),
            ("Black Widow", "movie", "Black Widow", "2021"),
            ("Shang-Chi", "movie", "Shang-Chi and the Legend of the Ten Rings", "2021"),
            ("Eternals", "movie", "Eternals", "2021"),
            ("Spider-Man: No Way Home", "movie", "Spider-Man: No Way Home", "2021"),
            ("Doctor Strange in the Multiverse of Madness", "movie",
             "Doctor Strange in the Multiverse of Madness", "2022"),
            ("Thor: Love and Thunder", "movie", "Thor: Love and Thunder", "2022"),
            ("Black Panther: Wakanda Forever", "movie",
             "Black Panther: Wakanda Forever", "2022"),
            ("Ant-Man and the Wasp: Quantumania", "movie",
             "Ant-Man and the Wasp: Quantumania", "2023"),
            ("Guardians of the Galaxy Vol. 3", "movie",
             "Guardians of the Galaxy Vol. 3", "2023"),
            ("The Marvels", "movie", "The Marvels", "2023"),
            ("Deadpool & Wolverine", "movie", "Deadpool & Wolverine", "2024"),
            ("Captain America: Brave New World", "movie",
             "Captain America: Brave New World", "2025"),
            ("Thunderbolts*", "movie", "Thunderbolts", "2025"),
            ("Fantastic Four: First Steps", "movie",
             "The Fantastic Four: First Steps", "2025"),
        ],
    },
    "sw": {
        "name": "🌌 Star Wars — الملحمة الرئيسية",
        "items": [
            ("A New Hope", "movie", "Star Wars", "1977"),
            ("The Empire Strikes Back", "movie", "The Empire Strikes Back", "1980"),
            ("Return of the Jedi", "movie", "Return of the Jedi", "1983"),
            ("The Phantom Menace", "movie", "The Phantom Menace", "1999"),
            ("Attack of the Clones", "movie", "Attack of the Clones", "2002"),
            ("Revenge of the Sith", "movie", "Revenge of the Sith", "2005"),
            ("The Force Awakens", "movie", "The Force Awakens", "2015"),
            ("The Last Jedi", "movie", "The Last Jedi", "2017"),
            ("The Rise of Skywalker", "movie", "The Rise of Skywalker", "2019"),
        ],
    },
    "hp": {
        "name": "⚡ Harry Potter",
        "items": [
            ("Philosopher's Stone", "movie",
             "Harry Potter and the Philosopher's Stone", "2001"),
            ("Chamber of Secrets", "movie",
             "Harry Potter and the Chamber of Secrets", "2002"),
            ("Prisoner of Azkaban", "movie",
             "Harry Potter and the Prisoner of Azkaban", "2004"),
            ("Goblet of Fire", "movie", "Harry Potter and the Goblet of Fire", "2005"),
            ("Order of the Phoenix", "movie",
             "Harry Potter and the Order of the Phoenix", "2007"),
            ("Half-Blood Prince", "movie",
             "Harry Potter and the Half-Blood Prince", "2009"),
            ("Deathly Hallows: Part 1", "movie",
             "Harry Potter and the Deathly Hallows: Part 1", "2010"),
            ("Deathly Hallows: Part 2", "movie",
             "Harry Potter and the Deathly Hallows: Part 2", "2011"),
        ],
    },
    "lotr": {
        "name": "💍 The Lord of the Rings والـ Hobbit",
        "items": [
            ("The Fellowship of the Ring", "movie",
             "The Lord of the Rings: The Fellowship of the Ring", "2001"),
            ("The Two Towers", "movie",
             "The Lord of the Rings: The Two Towers", "2002"),
            ("The Return of the King", "movie",
             "The Lord of the Rings: The Return of the King", "2003"),
            ("The Hobbit: An Unexpected Journey", "movie",
             "The Hobbit: An Unexpected Journey", "2012"),
            ("The Hobbit: The Desolation of Smaug", "movie",
             "The Hobbit: The Desolation of Smaug", "2013"),
            ("The Hobbit: The Battle of the Five Armies", "movie",
             "The Hobbit: The Battle of the Five Armies", "2014"),
        ],
    },
    "nolan": {
        "name": "🦇 The Dark Knight Trilogy",
        "items": [
            ("Batman Begins", "movie", "Batman Begins", "2005"),
            ("The Dark Knight", "movie", "The Dark Knight", "2008"),
            ("The Dark Knight Rises", "movie", "The Dark Knight Rises", "2012"),
        ],
    },
}

COLLECTION_CACHE = {}
COLLECTION_PAGE_SIZE = 10


def search_first_match(media_type, search, year):
    params = {"query": search, "include_adult": "false", "page": 1}

    if year:
        params["year" if media_type == "movie" else "first_air_date_year"] = year

    results = tmdb(f"/search/{media_type}", params).get("results", [])

    if not results:
        return None

    return (media_type, int(results[0]["id"]))


def show_collections_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    buttons = [
        [{"text": coll["name"], "callback_data": f"col:{key}:0"}]
        for key, coll in COLLECTIONS.items()
    ]

    buttons.append([
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🗂 <b>سلاسل جاهزة</b>\n\n"
        "اختر السلسلة وتابع أعمالها بالترتيب:",
        {"inline_keyboard": buttons}
    )


def show_collection(chat_id, key, page=0):
    coll = COLLECTIONS.get(key)

    if not coll:
        show_collections_menu(chat_id)
        return

    clear_screen(chat_id)

    items = coll["items"]
    total_pages = max(1, math.ceil(len(items) / COLLECTION_PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))
    start = page * COLLECTION_PAGE_SIZE

    buttons = []

    for index in range(start, min(start + COLLECTION_PAGE_SIZE, len(items))):
        label, _, _, year = items[index]

        buttons.append([{
            "text": f"{index + 1}. {label} ({year})"[:60],
            "callback_data": f"citem:{key}:{index}:{page}"
        }])

    navigation = []

    if page > 0:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"col:{key}:{page - 1}"
        })

    if page < total_pages - 1:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"col:{key}:{page + 1}"
        })

    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "⬅️ السلاسل", "callback_data": "colmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"{coll['name']}\nالصفحة {page + 1} من {total_pages}\n\n"
        "القائمة لتنظيم الأعمال داخل البوت، وليست بالضرورة ترتيب مشاهدة.",
        {"inline_keyboard": buttons}
    )


def show_collection_item(chat_id, key, index, page):
    coll = COLLECTIONS.get(key)

    if not coll or index < 0 or index >= len(coll["items"]):
        show_collections_menu(chat_id)
        return

    cache_key = (key, index)
    found = COLLECTION_CACHE.get(cache_key)

    if not found:
        _, media_type, search, year = coll["items"][index]
        found = search_first_match(media_type, search, year)

        if found:
            COLLECTION_CACHE[cache_key] = found

    if not found:
        clear_screen(chat_id)

        send_message(
            chat_id,
            "تعذر تحميل هذا العمل حاليًا.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": f"col:{key}:{page}"},
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]]}
        )
        return

    media_type, item_id = found
    show_details(chat_id, media_type, item_id, f"col_{key}", page)

# ==================================================
# TONIGHT PICKER
# ==================================================

# كل مزاج: (المفتاح، النص، معرّفات تصنيفات TMDB)
NIGHT_MOODS = {
    "movie": [
        ("fun", "😂 أبغى أضحك", "35"),
        ("action", "🔥 أكشن وإثارة", "28"),
        ("scary", "😱 رعب وتشويق", "27|53"),
        ("drama", "😢 دراما", "18"),
        ("scifi", "🚀 خيال علمي", "878"),
        ("love", "❤️ رومانسي", "10749"),
        ("anim", "🎨 أنيميشن", "16"),
    ],
    "tv": [
        ("fun", "😂 كوميدي", "35"),
        ("action", "🔥 أكشن ومغامرة", "10759"),
        ("mystery", "🕵️ غموض وجريمة", "9648|80"),
        ("drama", "😢 دراما", "18"),
        ("scifi", "🚀 خيال علمي وفانتازيا", "10765"),
        ("anim", "🎨 أنيميشن", "16"),
    ],
}

NIGHT_DURATIONS = [
    ("short", "⏱ أقل من ساعتين"),
    ("long", "🎞 ساعتين فأكثر"),
    ("any", "🤷 أي مدة"),
]


def show_night_start(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    send_message(
        chat_id,
        "🌙 <b>اختر لي الليلة</b>\n\nويش تبغى تشوف؟",
        {"inline_keyboard": [
            [
                {"text": "🎬 فيلم", "callback_data": "night:t:movie"},
                {"text": "📺 مسلسل", "callback_data": "night:t:tv"}
            ],
            [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
        ]}
    )


def show_night_moods(chat_id, media_type):
    clear_screen(chat_id)

    buttons = [
        [{
            "text": label,
            "callback_data": f"night:g:{media_type}:{key}"
        }]
        for key, label, _ in NIGHT_MOODS[media_type]
    ]

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "night:start"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🌙 <b>وش مزاجك الليلة؟</b>",
        {"inline_keyboard": buttons}
    )


def show_night_durations(chat_id, media_type, mood):
    clear_screen(chat_id)

    buttons = [
        [{
            "text": label,
            "callback_data": f"night:r:{media_type}:{mood}:{key}"
        }]
        for key, label in NIGHT_DURATIONS
    ]

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": f"night:t:{media_type}"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🌙 <b>كم المدة اللي تناسبك؟</b>",
        {"inline_keyboard": buttons}
    )


def show_night_results(chat_id, media_type, mood, duration):
    moods = {key: genres for key, _, genres in NIGHT_MOODS[media_type]}

    if mood not in moods:
        show_night_start(chat_id)
        return

    clear_screen(chat_id)

    params = {
        "with_genres": moods[mood],
        "sort_by": "popularity.desc",
        "include_adult": "false",
        "vote_average.gte": 6.5,
        "vote_count.gte": 300 if media_type == "movie" else 150,
        "page": random.randint(1, 5)
    }

    if media_type == "movie" and duration == "short":
        params["with_runtime.lte"] = 120
    elif media_type == "movie" and duration == "long":
        params["with_runtime.gte"] = 120

    result = tmdb(f"/discover/{media_type}", params)
    items = result.get("results", [])

    if not items and params["page"] != 1:
        params["page"] = 1
        items = tmdb(f"/discover/{media_type}", params).get("results", [])

    watched_ids = {
        row["item_id"]
        for row in get_watchlist(chat_id, "watched")
        if row["media_type"] == media_type
    }

    items = [item for item in items if item.get("id") not in watched_ids]
    random.shuffle(items)
    selected = items[:5]

    if not selected:
        send_message(
            chat_id,
            "ما لقيت اقتراحات مناسبة، جرّب مزاج ثاني.",
            {"inline_keyboard": [[
                {"text": "🌙 اقتراح جديد", "callback_data": "night:start"},
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]]}
        )
        return

    buttons = []

    for item in selected:
        title = get_title(item, media_type)
        rating = float(item.get("vote_average", 0))
        year = get_year(item, media_type)

        buttons.append([{
            "text": f"{title} ({year}) ⭐ {rating:.1f}"[:60],
            "callback_data": f"item:{media_type}:{item['id']}:night:0"
        }])

    buttons.append([{
        "text": "🔄 غيّر الاقتراحات",
        "callback_data": f"night:r:{media_type}:{mood}:{duration}"
    }])

    buttons.append([
        {"text": "🌙 اقتراح جديد", "callback_data": "night:start"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🌙 <b>اقتراحات الليلة</b>\n\n"
        "(استبعدت الأعمال اللي سجلتها «شاهدته»)",
        {"inline_keyboard": buttons}
    )


def handle_night_callback(chat_id, parts):
    action = parts[1] if len(parts) > 1 else "start"

    if action == "start":
        show_night_start(chat_id)
        return

    if action == "t" and len(parts) == 3 and valid_media(parts[2]):
        show_night_moods(chat_id, parts[2])
        return

    if action == "g" and len(parts) == 4 and valid_media(parts[2]):
        if parts[2] == "movie":
            show_night_durations(chat_id, parts[2], parts[3])
        else:
            show_night_results(chat_id, parts[2], parts[3], "any")
        return

    if action == "r" and len(parts) == 5 and valid_media(parts[2]):
        show_night_results(chat_id, parts[2], parts[3], parts[4])
        return

    show_night_start(chat_id)

# ==================================================
# WHERE TO WATCH
# ==================================================

PROVIDER_COUNTRIES = [
    ("SA", "السعودية"),
    ("AE", "الإمارات"),
    ("KW", "الكويت"),
    ("QA", "قطر"),
    ("EG", "مصر"),
    ("US", "أمريكا"),
]

PROVIDER_TYPES = [
    ("flatrate", "✅ اشتراك"),
    ("free", "🆓 مجاني"),
    ("ads", "🆓 مجاني بإعلانات"),
    ("rent", "💵 إيجار"),
    ("buy", "🛒 شراء"),
]


def show_providers(chat_id, media_type, item_id, origin, page):
    clear_screen(chat_id)

    data = tmdb(f"/{media_type}/{item_id}/watch/providers")
    results = data.get("results", {}) or {}

    chosen = None

    for code, country_name in PROVIDER_COUNTRIES:
        info = results.get(code)

        if info and any(info.get(key) for key, _ in PROVIDER_TYPES):
            chosen = (country_name, info)
            break

    back_row = [
        {
            "text": "⬅️ رجوع للعمل",
            "callback_data": f"item:{media_type}:{item_id}:{origin}:{page}"
        },
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ]

    if not chosen:
        send_message(
            chat_id,
            "📺 <b>أين أشاهده؟</b>\n\n"
            "ما لقيت منصات رسمية متاحة لهذا العمل حاليًا "
            "(السعودية، الإمارات، الكويت، قطر، مصر، أمريكا).",
            {"inline_keyboard": [back_row]}
        )
        return

    country_name, info = chosen

    lines = [f"📺 <b>أين أشاهده؟</b>\n🌍 البلد: {esc(country_name)}\n"]

    for key, label in PROVIDER_TYPES:
        providers = info.get(key) or []

        if providers:
            names = ", ".join(
                esc(provider.get("provider_name", ""))
                for provider in providers[:8]
            )
            lines.append(f"{label}: {names}")

    lines.append("\nالمنصات قد تختلف حسب بلدك. البيانات من JustWatch عبر TMDB.")

    buttons = []

    if info.get("link"):
        buttons.append([{
            "text": "🔗 صفحة المنصات",
            "url": info["link"]
        }])

    buttons.append(back_row)

    send_message(
        chat_id,
        "\n".join(lines),
        {"inline_keyboard": buttons}
    )

# ==================================================
# CAST, CREW AND PERSON PAGE
# ==================================================

def show_cast(chat_id, media_type, item_id, origin, page):
    clear_screen(chat_id)

    details = tmdb(
        f"/{media_type}/{item_id}",
        {"append_to_response": "credits"}
    )

    if not details or not details.get("id"):
        send_message(chat_id, "تعذر تحميل بيانات الطاقم.")
        return

    credits = details.get("credits", {})
    people = []
    seen = set()

    if media_type == "movie":
        for person in credits.get("crew", []):
            if person.get("job") == "Director" and person.get("id") not in seen:
                seen.add(person.get("id"))
                people.append(("🎬", person))
    else:
        for person in (details.get("created_by") or [])[:2]:
            if person.get("id") not in seen:
                seen.add(person.get("id"))
                people.append(("✍️", person))

    for person in credits.get("cast", [])[:8]:
        if person.get("id") not in seen:
            seen.add(person.get("id"))
            people.append(("🎭", person))

    buttons = []

    for icon, person in people:
        name = person.get("name")

        if not name or not person.get("id"):
            continue

        buttons.append([{
            "text": f"{icon} {name}"[:60],
            "callback_data": f"person:{person['id']}:{media_type}:{item_id}"
        }])

    if not buttons:
        send_message(chat_id, "ما لقيت بيانات الطاقم لهذا العمل.")
        return

    buttons.append([
        {
            "text": "⬅️ رجوع للعمل",
            "callback_data": f"item:{media_type}:{item_id}:{origin}:{page}"
        },
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    title = get_title(details, media_type)

    send_message(
        chat_id,
        f"👥 <b>طاقم {esc(title)}</b>\n\nاضغط على الاسم لعرض أشهر أعماله:",
        {"inline_keyboard": buttons}
    )


def show_person(chat_id, person_id, media_type="n", item_id=0):
    clear_screen(chat_id)

    person = tmdb(
        f"/person/{person_id}",
        {"append_to_response": "combined_credits"}
    )

    if not person or not person.get("id"):
        send_message(chat_id, "تعذر تحميل بيانات الشخص.")
        return

    name = person.get("name") or "Unknown"
    department = person.get("known_for_department") or ""
    birthday = person.get("birthday") or ""
    biography = (person.get("biography") or "").strip()

    if len(biography) > 350:
        biography = biography[:350].rstrip() + "..."

    credits = person.get("combined_credits", {})
    skipped_genres = {10763, 10767}
    works = {}

    entries = list(credits.get("cast", [])) + [
        entry for entry in credits.get("crew", [])
        if entry.get("job") == "Director"
    ]

    for entry in entries:
        entry_type = entry.get("media_type")

        if entry_type not in ("movie", "tv"):
            continue

        if int(entry.get("vote_count", 0) or 0) < 100:
            continue

        if skipped_genres & set(entry.get("genre_ids", []) or []):
            continue

        works[(entry_type, entry.get("id"))] = entry

    ordered = sorted(
        works.values(),
        key=lambda x: float(x.get("popularity", 0) or 0),
        reverse=True
    )[:10]

    buttons = []

    for entry in ordered:
        entry_type = entry["media_type"]
        title = get_title(entry, entry_type)
        year = get_year(entry, entry_type)
        rating = float(entry.get("vote_average", 0) or 0)

        buttons.append([{
            "text": f"{title} ({year}) ⭐ {rating:.1f}"[:60],
            "callback_data": f"item:{entry_type}:{entry['id']}:person:{person_id}"
        }])

    if media_type in ("movie", "tv") and item_id:
        back_data = f"cast:{media_type}:{item_id}:search:0"
    else:
        back_data = "main_menu"

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": back_data},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    caption = f"👤 <b>{esc(name)}</b>\n"

    if department:
        caption += f"🎯 {esc(department)}\n"

    if birthday:
        caption += f"🎂 {esc(birthday)}\n"

    if biography:
        caption += f"\n{esc(biography)}\n"

    caption += "\n🎬 <b>أشهر الأعمال:</b>" if buttons[:-1] else "\nما فيه أعمال مشهورة متاحة."

    send_message(
        chat_id,
        caption[:3900],
        {"inline_keyboard": buttons}
    )

# ==================================================
# SERIES TRACKER
# ==================================================

def get_progress(user_id, tv_id):
    with db() as con:
        return con.execute("""
            SELECT * FROM series_progress
            WHERE user_id=? AND tv_id=?
        """, (user_id, tv_id)).fetchone()


def set_progress(user_id, tv_id, season, episode):
    with db() as con:
        con.execute("""
            INSERT INTO series_progress(user_id, tv_id, season, episode)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, tv_id)
            DO UPDATE SET season=excluded.season, episode=excluded.episode
        """, (user_id, tv_id, season, episode))


def clear_progress(user_id, tv_id):
    with db() as con:
        con.execute("""
            DELETE FROM series_progress
            WHERE user_id=? AND tv_id=?
        """, (user_id, tv_id))


def real_seasons(details):
    seasons = [
        season for season in details.get("seasons", [])
        if int(season.get("season_number", 0) or 0) > 0
        and int(season.get("episode_count", 0) or 0) > 0
    ]

    seasons.sort(key=lambda s: s["season_number"])
    return seasons


def next_episode(seasons, season, episode):
    counts = {s["season_number"]: s["episode_count"] for s in seasons}

    if not counts:
        return None

    if season is None:
        return (min(counts), 1)

    if episode < counts.get(season, 0):
        return (season, episode + 1)

    later = [number for number in sorted(counts) if number > season]

    if later:
        return (later[0], 1)

    return None


def show_tracker(chat_id, tv_id):
    clear_screen(chat_id)

    details = tmdb(f"/tv/{tv_id}")

    if not details or not details.get("id"):
        send_message(chat_id, "تعذر تحميل بيانات المسلسل.")
        return

    title = get_title(details, "tv")
    seasons = real_seasons(details)
    progress = get_progress(chat_id, tv_id)

    lines = [f"📍 <b>{esc(title)}</b>\n"]

    if progress:
        lines.append(
            f"آخر حلقة شاهدتها: الموسم {progress['season']} · "
            f"الحلقة {progress['episode']}"
        )
        nxt = next_episode(seasons, progress["season"], progress["episode"])
    else:
        lines.append("ما بدأت تتابع هذا المسلسل بعد.")
        nxt = next_episode(seasons, None, 0)

    buttons = []

    if nxt:
        season_number, episode_number = nxt
        season_data = tmdb(f"/tv/{tv_id}/season/{season_number}")
        episode_info = next(
            (
                ep for ep in season_data.get("episodes", [])
                if ep.get("episode_number") == episode_number
            ),
            {}
        )

        episode_name = episode_info.get("name") or ""
        air_date = episode_info.get("air_date") or ""
        not_aired = bool(air_date) and air_date > date.today().isoformat()

        next_line = (
            f"\nالحلقة التالية: الموسم {season_number} · "
            f"الحلقة {episode_number}"
        )

        if episode_name:
            next_line += f" — {esc(episode_name)}"

        lines.append(next_line)

        if not_aired:
            lines.append(f"⏳ لم تُعرض بعد، موعدها: {esc(air_date)}")
        else:
            buttons.append([{
                "text": f"✅ شاهدت الحلقة {episode_number} (موسم {season_number})",
                "callback_data": f"trk:set:{tv_id}:{season_number}:{episode_number}"
            }])
    elif progress:
        lines.append("\n🎉 وصلت لآخر حلقة متاحة.")

    buttons.append([{
        "text": "🎯 تحديد تقدمي يدويًا",
        "callback_data": f"trk:seasons:{tv_id}"
    }])

    if progress:
        buttons.append([{
            "text": "🗑 مسح تقدمي",
            "callback_data": f"trk:clear:{tv_id}"
        }])

    buttons.append([
        {
            "text": "⬅️ رجوع للعمل",
            "callback_data": f"item:tv:{tv_id}:search:0"
        },
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "\n".join(lines),
        {"inline_keyboard": buttons}
    )


def show_track_seasons(chat_id, tv_id):
    clear_screen(chat_id)

    details = tmdb(f"/tv/{tv_id}")
    seasons = real_seasons(details) if details else []

    if not seasons:
        send_message(chat_id, "ما لقيت مواسم لهذا المسلسل.")
        return

    buttons = []

    for season in seasons:
        buttons.append([{
            "text": (
                f"الموسم {season['season_number']} "
                f"({season['episode_count']} حلقة)"
            ),
            "callback_data": f"trk:s:{tv_id}:{season['season_number']}:0"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": f"track:{tv_id}"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🎯 <b>اختر الموسم:</b>",
        {"inline_keyboard": buttons}
    )


def show_track_episodes(chat_id, tv_id, season_number, page):
    clear_screen(chat_id)

    details = tmdb(f"/tv/{tv_id}")
    seasons = real_seasons(details) if details else []

    count = next(
        (
            s["episode_count"] for s in seasons
            if s["season_number"] == season_number
        ),
        0
    )

    if not count:
        send_message(chat_id, "ما لقيت حلقات لهذا الموسم.")
        return

    per_page = 30
    total_pages = max(1, math.ceil(count / per_page))
    page = max(0, min(page, total_pages - 1))
    start = page * per_page + 1
    end = min(start + per_page - 1, count)

    buttons = []
    row = []

    for episode in range(start, end + 1):
        row.append({
            "text": str(episode),
            "callback_data": f"trk:set:{tv_id}:{season_number}:{episode}"
        })

        if len(row) == 6:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    navigation = []

    if page > 0:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"trk:s:{tv_id}:{season_number}:{page - 1}"
        })

    if page < total_pages - 1:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"trk:s:{tv_id}:{season_number}:{page + 1}"
        })

    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "⬅️ المواسم", "callback_data": f"trk:seasons:{tv_id}"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"🎯 <b>الموسم {season_number}</b>\n\n"
        "اختر آخر حلقة شاهدتها:",
        {"inline_keyboard": buttons}
    )


def show_tracked_list(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT * FROM series_progress
            WHERE user_id=?
            ORDER BY rowid DESC
            LIMIT 20
        """, (chat_id,)).fetchall()

    if not rows:
        send_message(
            chat_id,
            "ما عندك مسلسلات تتابعها حاليًا.\n"
            "افتح أي مسلسل واضغط «📍 تتبع المسلسل».",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "watchmenu"}
            ]]}
        )
        return

    buttons = []

    for row in rows:
        details = tmdb(f"/tv/{row['tv_id']}")

        if not details:
            continue

        title = get_title(details, "tv")

        buttons.append([{
            "text": f"{title} · م{row['season']} ح{row['episode']}"[:60],
            "callback_data": f"track:{row['tv_id']}"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "watchmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "📍 <b>مسلسلاتي (المتابعة)</b>",
        {"inline_keyboard": buttons}
    )


def handle_track_callback(chat_id, parts):
    action = parts[1] if len(parts) > 1 else ""

    if action == "seasons" and len(parts) == 3 and parts[2].isdigit():
        show_track_seasons(chat_id, int(parts[2]))
        return

    if (
        action == "s" and len(parts) == 5
        and all(p.isdigit() for p in parts[2:])
    ):
        show_track_episodes(chat_id, int(parts[2]), int(parts[3]), int(parts[4]))
        return

    if (
        action == "set" and len(parts) == 5
        and all(p.isdigit() for p in parts[2:])
    ):
        tv_id, season, episode = int(parts[2]), int(parts[3]), int(parts[4])
        set_progress(chat_id, tv_id, season, episode)
        show_tracker(chat_id, tv_id)
        return

    if action == "clear" and len(parts) == 3 and parts[2].isdigit():
        clear_progress(chat_id, int(parts[2]))
        show_tracker(chat_id, int(parts[2]))
        return

# ==================================================
# STATS, RATINGS MANAGEMENT AND REVIEWS
# ==================================================

def show_stats(chat_id):
    clear_screen(chat_id)

    with db() as con:
        status_rows = con.execute("""
            SELECT status, COUNT(*) AS n FROM watchlist
            WHERE user_id=? GROUP BY status
        """, (chat_id,)).fetchall()

        rating_row = con.execute("""
            SELECT AVG(rating) AS avg_rating, COUNT(*) AS n
            FROM user_ratings WHERE user_id=? AND rating>0
        """, (chat_id,)).fetchone()

        distribution = con.execute("""
            SELECT rating, COUNT(*) AS n FROM user_ratings
            WHERE user_id=? AND rating>0
            GROUP BY rating ORDER BY rating DESC
        """, (chat_id,)).fetchall()

        review_row = con.execute("""
            SELECT COUNT(*) AS n FROM user_ratings
            WHERE user_id=? AND COALESCE(review, '') != ''
        """, (chat_id,)).fetchone()

        track_row = con.execute("""
            SELECT COUNT(*) AS n FROM series_progress WHERE user_id=?
        """, (chat_id,)).fetchone()

        recent = con.execute("""
            SELECT media_type, item_id FROM watchlist
            WHERE user_id=? AND status IN ('watched', 'fav')
            ORDER BY rowid DESC LIMIT 10
        """, (chat_id,)).fetchall()

    counts = {row["status"]: row["n"] for row in status_rows}

    lines = [
        "📊 <b>إحصائياتك</b>\n",
        f"📌 أبغى أشوفه: {counts.get('want', 0)}",
        f"✅ شاهدته: {counts.get('watched', 0)}",
        f"❤️ المفضلة: {counts.get('fav', 0)}",
        f"📍 مسلسلات تتابعها: {track_row['n'] if track_row else 0}",
    ]

    lines.append(f"🏅 لقبك: {badge_for(counts.get('watched', 0))}")

    rated = rating_row["n"] if rating_row else 0

    if rated and rating_row["avg_rating"] is not None:
        lines.append(
            f"\n⭐ عدد تقييماتك: {rated}\n"
            f"⭐ متوسط تقييماتك: {rating_row['avg_rating']:.1f} من 5"
        )

        spread = " · ".join(
            f"{row['rating']}⭐ × {row['n']}" for row in distribution
        )
        lines.append(f"توزيع التقييمات: {spread}")
    else:
        lines.append("\n⭐ ما قيّمت أي عمل بعد.")

    lines.append(f"📝 عدد مراجعاتك: {review_row['n'] if review_row else 0}")

    genre_counter = Counter()

    for row in recent:
        details = tmdb(f"/{row['media_type']}/{row['item_id']}")

        for genre in (details or {}).get("genres", []):
            if genre.get("name"):
                genre_counter[genre["name"]] += 1

    if genre_counter:
        top = genre_counter.most_common(2)
        names = "، ".join(GENRE_AR.get(name, name) for name, _ in top)
        lines.append(f"\n🎭 أكثر أنواع تشاهدها (من آخر أعمالك): {esc(names)}")

    send_message(
        chat_id,
        "\n".join(lines),
        {"inline_keyboard": [
            [{"text": "📝 مراجعاتي", "callback_data": "myreviews"}],
            [
                {"text": "⬅️ رجوع", "callback_data": "watchmenu"},
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]
        ]}
    )


def show_my_reviews(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT * FROM user_ratings
            WHERE user_id=? AND COALESCE(review, '') != ''
            ORDER BY rowid DESC LIMIT 20
        """, (chat_id,)).fetchall()

    if not rows:
        send_message(
            chat_id,
            "ما كتبت أي مراجعة حتى الآن.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "watchmenu"}
            ]]}
        )
        return

    buttons = []

    for row in rows:
        details = tmdb(f"/{row['media_type']}/{row['item_id']}")

        if not details:
            continue

        title = get_title(details, row["media_type"])

        buttons.append([{
            "text": f"📝 {title}"[:60],
            "callback_data": f"myrev:{row['media_type']}:{row['item_id']}"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "watchmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "📝 <b>مراجعاتي</b>",
        {"inline_keyboard": buttons}
    )


def show_my_review(chat_id, media_type, item_id):
    clear_screen(chat_id)

    row = get_user_rating(chat_id, media_type, item_id)
    review = ((row["review"] if row else "") or "").strip()
    rating = row["rating"] if row else 0

    back_row = [
        {
            "text": "⬅️ رجوع للعمل",
            "callback_data": f"item:{media_type}:{item_id}:list:0"
        },
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ]

    if not row or (not review and not rating):
        send_message(
            chat_id,
            "ما عندك تقييم أو مراجعة لهذا العمل.",
            {"inline_keyboard": [back_row]}
        )
        return

    details = tmdb(f"/{media_type}/{item_id}")
    title = get_title(details, media_type) if details else "العمل"

    text = f"📖 <b>{esc(title)}</b>\n\n"
    text += f"⭐ تقييمك: {'⭐' * rating if rating else 'بدون تقييم'}\n\n"
    text += f"📝 مراجعتك:\n{esc(review)}" if review else "📝 ما كتبت مراجعة."

    buttons = [[{
        "text": "✏️ اكتب أو عدّل المراجعة",
        "callback_data": f"review:{media_type}:{item_id}"
    }]]

    if review:
        buttons.append([{
            "text": "🗑 حذف المراجعة",
            "callback_data": f"delrev:{media_type}:{item_id}"
        }])

    if rating:
        buttons.append([{
            "text": "🗑 حذف التقييم",
            "callback_data": f"delrate:{media_type}:{item_id}"
        }])

    buttons.append(back_row)

    send_message(chat_id, text[:3900], {"inline_keyboard": buttons})


def delete_rating_part(user_id, media_type, item_id, part):
    with db() as con:
        if part == "rating":
            con.execute("""
                UPDATE user_ratings SET rating=0
                WHERE user_id=? AND media_type=? AND item_id=?
            """, (user_id, media_type, item_id))
        else:
            con.execute("""
                UPDATE user_ratings SET review=''
                WHERE user_id=? AND media_type=? AND item_id=?
            """, (user_id, media_type, item_id))

        con.execute("""
            DELETE FROM user_ratings
            WHERE user_id=? AND media_type=? AND item_id=?
            AND rating=0 AND COALESCE(review, '')=''
        """, (user_id, media_type, item_id))


def handle_delete_rating(chat_id, parts, part):
    if len(parts) == 3 and valid_media(parts[1]) and parts[2].isdigit():
        media_type, item_id = parts[1], int(parts[2])
        delete_rating_part(chat_id, media_type, item_id, part)

        clear_screen(chat_id)

        send_message(
            chat_id,
            "🗑 تم الحذف.",
            {"inline_keyboard": [[
                {
                    "text": "⬅️ العودة للعمل",
                    "callback_data": f"item:{media_type}:{item_id}:list:0"
                },
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]]}
        )

# ==================================================
# EXTRA CALLBACK AND MESSAGE ROUTERS
# ==================================================

def handle_extra_callback(chat_id, data):
    if handle_more_callback(chat_id, data):
        return True

    parts = data.split(":")
    command = parts[0]

    if data == "colmenu":
        show_collections_menu(chat_id)
        return True

    if command == "col" and len(parts) == 3 and parts[2].isdigit():
        show_collection(chat_id, parts[1], int(parts[2]))
        return True

    if (
        command == "citem" and len(parts) == 4
        and parts[2].isdigit() and parts[3].isdigit()
    ):
        show_collection_item(chat_id, parts[1], int(parts[2]), int(parts[3]))
        return True

    if command == "night":
        handle_night_callback(chat_id, parts)
        return True

    if (
        command == "prov" and len(parts) == 5
        and valid_media(parts[1]) and parts[2].isdigit() and parts[4].isdigit()
    ):
        show_providers(chat_id, parts[1], int(parts[2]), parts[3], int(parts[4]))
        return True

    if (
        command == "cast" and len(parts) == 5
        and valid_media(parts[1]) and parts[2].isdigit() and parts[4].isdigit()
    ):
        show_cast(chat_id, parts[1], int(parts[2]), parts[3], int(parts[4]))
        return True

    if (
        command == "person" and len(parts) == 4
        and parts[1].isdigit() and parts[3].isdigit()
    ):
        show_person(chat_id, int(parts[1]), parts[2], int(parts[3]))
        return True

    if command == "track" and len(parts) == 2 and parts[1].isdigit():
        show_tracker(chat_id, int(parts[1]))
        return True

    if command == "trk":
        handle_track_callback(chat_id, parts)
        return True

    if data == "mytrack":
        show_tracked_list(chat_id)
        return True

    if data == "stats":
        show_stats(chat_id)
        return True

    if data == "myreviews":
        show_my_reviews(chat_id)
        return True

    if (
        command == "myrev" and len(parts) == 3
        and valid_media(parts[1]) and parts[2].isdigit()
    ):
        show_my_review(chat_id, parts[1], int(parts[2]))
        return True

    if command == "delrate":
        handle_delete_rating(chat_id, parts, "rating")
        return True

    if command == "delrev":
        handle_delete_rating(chat_id, parts, "review")
        return True

    if command == "admin":
        handle_admin_callback(chat_id, parts)
        return True

    return False


def menu_button_texts():
    return {
        button["text"]
        for row in main_keyboard()["keyboard"]
        for button in row
    }


def handle_extra_message(chat_id, text):
    if handle_more_message(chat_id, text):
        return True

    if text == "/myid":
        send_message(
            chat_id,
            f"معرّفك في تيليجرام: <code>{chat_id}</code>"
        )
        return True

    if text == "/admin":
        if not ADMIN_IDS:
            send_message(
                chat_id,
                "لوحة الأدمن غير مفعّلة بعد: لازم يضاف متغير ADMIN_IDS."
            )
        elif not is_admin(chat_id):
            send_message(chat_id, "هذه الميزة للأدمن فقط.")
        else:
            show_admin_menu(chat_id)

        return True

    pending = PENDING_ACTION.get(chat_id)

    if pending and pending.get("type") == "admin_announce":
        PENDING_ACTION.pop(chat_id, None)
        if not is_admin(chat_id):
            send_message(chat_id, "هذه الميزة للأدمن فقط.")
            return True
        process_admin_announcement(chat_id, text)
        return True

    if pending and pending.get("type") == "admin_add":
        if text in menu_button_texts():
            PENDING_ACTION.pop(chat_id, None)
            return False

        if not is_admin(chat_id):
            PENDING_ACTION.pop(chat_id, None)
            return False

        process_admin_links(chat_id, text)
        return True

    if text == "🌙 اختر لي الليلة":
        show_night_start(chat_id)
        return True

    if text == "🗂 سلاسل جاهزة":
        show_collections_menu(chat_id)
        return True

    return False


# ==================================================
# DASHBOARD, USERS, BROADCAST, ALERTS AND MORE (v4)
# ==================================================

import time
import threading
import traceback
import urllib.error
from datetime import datetime, timedelta


def init_more_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS bot_users (
                user_id INTEGER PRIMARY KEY,
                first_seen TEXT,
                last_seen TEXT,
                blocked INTEGER DEFAULT 0
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS search_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT,
                results INTEGER,
                created TEXT
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS item_stats (
                media_type TEXT,
                item_id INTEGER,
                title TEXT,
                year TEXT DEFAULT '',
                views INTEGER DEFAULT 0,
                PRIMARY KEY(media_type, item_id)
            )
        """)


init_more_db()

BROADCAST_DRAFT = {}
ERROR_THROTTLE = {}

# ==================================================
# LOW LEVEL TELEGRAM + ERROR ALERTS
# ==================================================

def telegram_raw(method, data):
    """يرجع (نجح؟، رمز الاستجابة). لا يرمي أخطاء."""
    if not BOT_TOKEN:
        return False, 0

    req = urllib.request.Request(
        f"{TELEGRAM_API}/{method}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode("utf-8"))
            return bool(body.get("ok")), 200
    except urllib.error.HTTPError as e:
        return False, e.code
    except Exception:
        return False, 0


def report_error(source, message):
    """يرسل تنبيه خطأ للأدمن (مرة كل 15 دقيقة لنفس المصدر)."""
    log_error_row(source, message)

    try:
        if not ADMIN_IDS:
            return

        now = time.time()
        last = ERROR_THROTTLE.get(source, 0)

        if now - last < 900:
            return

        ERROR_THROTTLE[source] = now

        text = f"⚠️ خطأ في CINEMA WATCH\nالمصدر: {source}\n\n{str(message)[:700]}"

        for admin_id in ADMIN_IDS:
            telegram_raw("sendMessage", {"chat_id": admin_id, "text": text})
    except Exception as e:
        print("report_error failed:", e)

# ==================================================
# USERS + LOGS
# ==================================================

def track_user(update):
    try:
        source = None

        if "callback_query" in update:
            source = update["callback_query"].get("from")
        elif "message" in update:
            source = update["message"].get("from")

        if not source or source.get("is_bot") or not source.get("id"):
            return None

        user_id = int(source["id"])
        now = datetime.now().isoformat(timespec="seconds")

        with db() as con:
            con.execute("""
                INSERT INTO bot_users(user_id, first_seen, last_seen, blocked)
                VALUES (?, ?, ?, 0)
                ON CONFLICT(user_id)
                DO UPDATE SET last_seen=excluded.last_seen, blocked=0
            """, (user_id, now, now))

        schedule_backup(300)
        return user_id
    except Exception as e:
        print("track_user error:", e)
        return None


def log_search(chat_id, query, count):
    try:
        with db() as con:
            con.execute("""
                INSERT INTO search_log(query, results, created)
                VALUES (?, ?, ?)
            """, (
                str(query).strip().lower()[:80],
                int(count),
                datetime.now().isoformat(timespec="seconds")
            ))
    except Exception as e:
        print("log_search error:", e)


def log_item_view(media_type, item_id, title, year):
    try:
        with db() as con:
            con.execute("""
                INSERT INTO item_stats(media_type, item_id, title, year, views)
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(media_type, item_id)
                DO UPDATE SET views=views+1, title=excluded.title, year=excluded.year
            """, (media_type, item_id, title, year))
    except Exception as e:
        print("log_item_view error:", e)


def known_title(media_type, item_id):
    with db() as con:
        row = con.execute("""
            SELECT title FROM item_stats WHERE media_type=? AND item_id=?
        """, (media_type, item_id)).fetchone()

    if row and row["title"]:
        return row["title"]

    details = tmdb(f"/{media_type}/{item_id}")

    if details:
        return get_title(details, media_type)

    return "عمل"

# ==================================================
# ADMIN DASHBOARD
# ==================================================

def show_admin_stats(chat_id):
    clear_screen(chat_id)

    today = date.today().isoformat()
    week_ago = (date.today() - timedelta(days=7)).isoformat()

    with db() as con:
        def one(sql, params=()):
            return con.execute(sql, params).fetchone()["n"]

        total = one("SELECT COUNT(*) AS n FROM bot_users")
        new_today = one(
            "SELECT COUNT(*) AS n FROM bot_users WHERE substr(first_seen,1,10)=?",
            (today,)
        )
        active_today = one(
            "SELECT COUNT(*) AS n FROM bot_users WHERE substr(last_seen,1,10)=?",
            (today,)
        )
        active_week = one(
            "SELECT COUNT(*) AS n FROM bot_users WHERE substr(last_seen,1,10)>=?",
            (week_ago,)
        )
        blocked = one("SELECT COUNT(*) AS n FROM bot_users WHERE blocked=1")

        searches_today = one(
            "SELECT COUNT(*) AS n FROM search_log WHERE substr(created,1,10)=?",
            (today,)
        )
        searches_total = one("SELECT COUNT(*) AS n FROM search_log")

        top_queries = con.execute("""
            SELECT query, COUNT(*) AS n FROM search_log
            GROUP BY query ORDER BY n DESC LIMIT 5
        """).fetchall()

        top_items = con.execute("""
            SELECT title, year, views FROM item_stats
            ORDER BY views DESC LIMIT 5
        """).fetchall()

        candidates = con.execute("""
            SELECT media_type, title, year, views FROM item_stats
            ORDER BY views DESC LIMIT 60
        """).fetchall()

        saved_total = one("SELECT COUNT(*) AS n FROM watchlist")
        ratings_total = one("SELECT COUNT(*) AS n FROM user_ratings WHERE rating>0")
        reviews_total = one(
            "SELECT COUNT(*) AS n FROM user_ratings WHERE COALESCE(review,'')!=''"
        )
        custom_total = one("SELECT COUNT(*) AS n FROM custom_links")

    missing = []

    for row in candidates:
        if row["media_type"] == "movie":
            has_link = find_movie_url(row["title"], row["year"])
        else:
            has_link = find_series_url(row["title"])

        if not has_link:
            missing.append(row)

        if len(missing) >= 8:
            break

    lines = [
        "📊 <b>إحصائيات البوت</b>\n",
        f"👥 المستخدمون: {total}",
        f"🆕 جدد اليوم: {new_today}",
        f"🟢 نشطون اليوم: {active_today}",
        f"📅 نشطون آخر 7 أيام: {active_week}",
        f"🚫 حظروا البوت: {blocked}",
        f"\n🔎 عمليات البحث: اليوم {searches_today} · الكل {searches_total}",
    ]

    if top_queries:
        lines.append("\n🔥 <b>أكثر ما بحثوا عنه:</b>")
        for row in top_queries:
            lines.append(f"• {esc(row['query'])} ({row['n']})")

    if top_items:
        lines.append("\n👁 <b>أكثر الأعمال مشاهدة في البوت:</b>")
        for row in top_items:
            year = f" ({esc(row['year'])})" if row["year"] else ""
            lines.append(f"• {esc(row['title'])}{year} — {row['views']}")

    if missing:
        lines.append("\n🔗 <b>مطلوبة وبدون رابط مشاهدة:</b>")
        for row in missing:
            year = f" ({esc(row['year'])})" if row["media_type"] == "movie" else ""
            lines.append(f"• {esc(row['title'])}{year} — {row['views']}")

    lines.append(
        f"\n📚 محفوظات المستخدمين: {saved_total}"
        f"\n⭐ تقييمات: {ratings_total} · 📝 مراجعات: {reviews_total}"
        f"\n🔗 روابط أضفتها من اللوحة: {custom_total}"
    )

    QUICKADD_CANDIDATES[chat_id] = [
        (row["media_type"], row["title"], row["year"]) for row in missing[:6]
    ]

    quick_rows = [
        [{
            "text": f"➕ رابط: {row['title'][:28]}",
            "callback_data": f"admin:q:{index}"
        }]
        for index, row in enumerate(missing[:6])
    ]

    send_message(
        chat_id,
        "\n".join(lines)[:3900],
        {"inline_keyboard": quick_rows + [
            [{"text": "🔄 تحديث", "callback_data": "admin:stats"}],
            [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
        ]}
    )

# ==================================================
# BROADCAST
# ==================================================

def count_recipients():
    with db() as con:
        return con.execute(
            "SELECT COUNT(*) AS n FROM bot_users WHERE blocked=0"
        ).fetchone()["n"]


def run_broadcast(admin_id, text):
    with db() as con:
        ids = [
            row["user_id"] for row in con.execute(
                "SELECT user_id FROM bot_users WHERE blocked=0"
            ).fetchall()
        ]

    sent_count = 0
    failed = 0
    blocked_now = 0

    for user_id in ids:
        ok, code = telegram_raw("sendMessage", {
            "chat_id": user_id,
            "text": text,
            "disable_web_page_preview": True
        })

        if ok:
            sent_count += 1
        else:
            failed += 1

            if code == 403:
                blocked_now += 1

                try:
                    with db() as con:
                        con.execute(
                            "UPDATE bot_users SET blocked=1 WHERE user_id=?",
                            (user_id,)
                        )
                except Exception as e:
                    print("blocked update error:", e)

        time.sleep(0.06)

    telegram_raw("sendMessage", {
        "chat_id": admin_id,
        "text": (
            "📢 انتهى إرسال الإعلان\n\n"
            f"✅ وصل: {sent_count}\n"
            f"❌ فشل: {failed}\n"
            f"🚫 حظروا البوت: {blocked_now}"
        )
    })


# ==================================================
# REMINDERS DELIVERY
# ==================================================

def deliver_due_reminders(user_id=None):
    today = date.today().isoformat()

    with db() as con:
        if user_id is None:
            rows = con.execute("""
                SELECT user_id, media_type, item_id FROM reminders
                WHERE notified=0 AND release_date<=? LIMIT 50
            """, (today,)).fetchall()
        else:
            rows = con.execute("""
                SELECT user_id, media_type, item_id FROM reminders
                WHERE notified=0 AND release_date<=? AND user_id=? LIMIT 20
            """, (today, user_id)).fetchall()

    for row in rows:
        with db() as con:
            cursor = con.execute("""
                UPDATE reminders SET notified=1
                WHERE user_id=? AND media_type=? AND item_id=? AND notified=0
            """, (row["user_id"], row["media_type"], row["item_id"]))
            claimed = cursor.rowcount == 1

        if not claimed:
            continue

        title = known_title(row["media_type"], row["item_id"])

        ok, code = telegram_raw("sendMessage", {
            "chat_id": row["user_id"],
            "text": f"🔔 تذكير: نزل اليوم «{title}»",
            "reply_markup": {"inline_keyboard": [[{
                "text": "🎬 افتح العمل",
                "callback_data": f"item:{row['media_type']}:{row['item_id']}:search:0"
            }]]}
        })

        if not ok and code != 403:
            with db() as con:
                con.execute("""
                    UPDATE reminders SET notified=0
                    WHERE user_id=? AND media_type=? AND item_id=?
                """, (row["user_id"], row["media_type"], row["item_id"]))


def reminder_loop():
    time.sleep(60)

    while True:
        try:
            deliver_due_reminders()
        except Exception as e:
            print("Reminder loop error:", e)

        time.sleep(1800)


if BOT_TOKEN:
    threading.Thread(target=reminder_loop, daemon=True).start()

# ==================================================
# SHARE LINK (DEEP LINK)
# ==================================================

BOT_USERNAME_CACHE = {"name": None}


def get_bot_username():
    if BOT_USERNAME_CACHE["name"]:
        return BOT_USERNAME_CACHE["name"]

    result = telegram("getMe")
    name = (result.get("result") or {}).get("username")

    if name:
        BOT_USERNAME_CACHE["name"] = name

    return name


def share_button(media_type, item_id, title):
    username = get_bot_username()

    if not username:
        return None

    payload = ("m" if media_type == "movie" else "t") + str(item_id)
    link = f"https://t.me/{username}?start={payload}"

    url = "https://t.me/share/url?" + urllib.parse.urlencode({
        "url": link,
        "text": f"🎬 {title} — شاهد التفاصيل في CINEMA WATCH"
    })

    return {"text": "📤 شارك العمل", "url": url}

# ==================================================
# SEARCH HELPERS
# ==================================================

def has_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", str(text or "")))


def search_people_buttons(query):
    language = "ar" if has_arabic(query) else "en-US"

    result = tmdb("/search/person", {
        "query": query,
        "include_adult": "false",
        "page": 1
    }, language=language)

    buttons = []

    for person in result.get("results", [])[:4]:
        name = person.get("name")

        if not name or not person.get("id"):
            continue

        if float(person.get("popularity", 0) or 0) < 10:
            continue

        buttons.append([{
            "text": f"👤 {name}"[:60],
            "callback_data": f"person:{person['id']}:n:0"
        }])

        if len(buttons) == 2:
            break

    return buttons

# ==================================================
# BROWSE BY GENRE
# ==================================================

BROWSE_GENRES = {
    "movie": [
        (28, "💥 أكشن"), (12, "🧭 مغامرة"), (16, "🎨 أنيميشن"),
        (35, "😂 كوميدي"), (80, "🕵️ جريمة"), (18, "🎭 دراما"),
        (10751, "👨‍👩‍👧 عائلي"), (14, "🧙 فانتازيا"), (27, "😱 رعب"),
        (9648, "🔍 غموض"), (10749, "❤️ رومانسي"), (878, "🚀 خيال علمي"),
        (53, "😰 إثارة"), (10752, "⚔️ حرب"), (99, "🎥 وثائقي"),
        (36, "📜 تاريخي"),
    ],
    "tv": [
        (10759, "💥 أكشن ومغامرة"), (16, "🎨 أنيميشن"), (35, "😂 كوميدي"),
        (80, "🕵️ جريمة"), (99, "🎥 وثائقي"), (18, "🎭 دراما"),
        (10751, "👨‍👩‍👧 عائلي"), (9648, "🔍 غموض"),
        (10765, "🚀 خيال علمي وفانتازيا"), (10768, "⚔️ حرب وسياسة"),
    ],
}


def show_browse_start(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    send_message(
        chat_id,
        "🎭 <b>تصفح حسب النوع</b>\n\nوش تبغى تتصفح؟",
        {"inline_keyboard": [
            [
                {"text": "🎬 أفلام", "callback_data": "gb:t:movie"},
                {"text": "📺 مسلسلات", "callback_data": "gb:t:tv"}
            ],
            [{"text": "⬅️ رجوع", "callback_data": "recommendmenu"}]
        ]}
    )


def show_browse_genres(chat_id, media_type):
    clear_screen(chat_id)

    genres = BROWSE_GENRES[media_type]
    buttons = []
    row = []

    for genre_id, label in genres:
        row.append({
            "text": label,
            "callback_data": f"gb:l:{media_type}:{genre_id}:1"
        })

        if len(row) == 2:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "gb:start"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🎭 <b>اختر النوع:</b>",
        {"inline_keyboard": buttons}
    )


def show_browse_list(chat_id, media_type, genre_id, page):
    clear_screen(chat_id)

    page = max(1, min(page, 10))
    api_page = (page - 1) // 2 + 1
    offset = ((page - 1) % 2) * 10

    result = tmdb(f"/discover/{media_type}", {
        "with_genres": genre_id,
        "sort_by": "vote_average.desc",
        "vote_count.gte": 500 if media_type == "movie" else 200,
        "include_adult": "false",
        "page": api_page
    })

    items = result.get("results", [])[offset:offset + 10]

    if not items:
        send_message(
            chat_id,
            "ما لقيت أعمال لهذا النوع.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": f"gb:t:{media_type}"}
            ]]}
        )
        return

    buttons = []

    for index, item in enumerate(items, start=(page - 1) * 10 + 1):
        title = get_title(item, media_type)
        rating = float(item.get("vote_average", 0) or 0)

        buttons.append([{
            "text": f"{index}. {title} ⭐ {rating:.1f}"[:60],
            "callback_data": f"item:{media_type}:{item['id']}:gb{genre_id}:{page}"
        }])

    navigation = []

    if page > 1:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"gb:l:{media_type}:{genre_id}:{page - 1}"
        })

    if page < 10 and len(items) == 10:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"gb:l:{media_type}:{genre_id}:{page + 1}"
        })

    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "⬅️ الأنواع", "callback_data": f"gb:t:{media_type}"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    label = next(
        (name for gid, name in BROWSE_GENRES[media_type] if gid == genre_id),
        "النوع"
    )

    send_message(
        chat_id,
        f"{label} — الأعلى تقييمًا\nالصفحة {page}\n\nاختر العمل:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# BROWSE BY DECADE
# ==================================================

DECADES = [
    (1950, "🕰 الخمسينات"), (1960, "🕰 الستينات"), (1970, "🕰 السبعينات"),
    (1980, "📼 الثمانينات"), (1990, "📀 التسعينات"), (2000, "💿 الألفينات"),
    (2010, "📱 عقد 2010"), (2020, "🎞 عقد 2020"),
]


def show_decades_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION.pop(chat_id, None)
    clear_screen(chat_id)

    buttons = []
    row = []

    for decade, label in DECADES:
        row.append({"text": label, "callback_data": f"dc:l:{decade}:1"})

        if len(row) == 2:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "recommendmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "🕰 <b>أفضل أفلام كل عقد</b>\n\nاختر العقد:",
        {"inline_keyboard": buttons}
    )


def show_decade_list(chat_id, decade, page):
    clear_screen(chat_id)

    if decade not in [d for d, _ in DECADES]:
        show_decades_menu(chat_id)
        return

    page = max(1, min(page, 10))
    api_page = (page - 1) // 2 + 1
    offset = ((page - 1) % 2) * 10

    result = tmdb("/discover/movie", {
        "primary_release_date.gte": f"{decade}-01-01",
        "primary_release_date.lte": f"{decade + 9}-12-31",
        "sort_by": "vote_average.desc",
        "vote_count.gte": 1000,
        "include_adult": "false",
        "page": api_page
    })

    items = result.get("results", [])[offset:offset + 10]

    if not items:
        send_message(
            chat_id,
            "ما لقيت أفلام لهذا العقد.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "dc:menu"}
            ]]}
        )
        return

    buttons = []

    for index, item in enumerate(items, start=(page - 1) * 10 + 1):
        title = get_title(item, "movie")
        rating = float(item.get("vote_average", 0) or 0)
        year = get_year(item, "movie")

        buttons.append([{
            "text": f"{index}. {title} ({year}) ⭐ {rating:.1f}"[:60],
            "callback_data": f"item:movie:{item['id']}:dc{decade}:{page}"
        }])

    navigation = []

    if page > 1:
        navigation.append({
            "text": "⬅️ السابق",
            "callback_data": f"dc:l:{decade}:{page - 1}"
        })

    if page < 10 and len(items) == 10:
        navigation.append({
            "text": "التالي ➡️",
            "callback_data": f"dc:l:{decade}:{page + 1}"
        })

    if navigation:
        buttons.append(navigation)

    buttons.append([
        {"text": "⬅️ العقود", "callback_data": "dc:menu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"🕰 أفلام عقد {decade} — الأعلى تقييمًا\nالصفحة {page}\n\nاختر العمل:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# DAILY PICK
# ==================================================

DAILY_CACHE = {}


def show_daily_pick(chat_id):
    today = date.today().isoformat()
    picked = DAILY_CACHE.get(today)

    if not picked:
        rng = random.Random(today)
        media_type = rng.choice(["movie", "tv"])

        result = tmdb(f"/trending/{media_type}/week")
        items = [
            item for item in result.get("results", [])
            if float(item.get("vote_average", 0) or 0) >= 6.5
        ]

        if not items:
            send_message(chat_id, "تعذر تحديد عمل اليوم حاليًا، جرّب بعد شوي.")
            return

        item = rng.choice(items)
        picked = (media_type, int(item["id"]))
        DAILY_CACHE.clear()
        DAILY_CACHE[today] = picked

    show_details(chat_id, picked[0], picked[1], "daily", 0)

# ==================================================
# PERSONAL RECOMMENDATIONS
# ==================================================

def show_personal_recs(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rated = con.execute("""
            SELECT media_type, item_id FROM user_ratings
            WHERE user_id=? AND rating>=4 ORDER BY rowid DESC LIMIT 4
        """, (chat_id,)).fetchall()

        favs = con.execute("""
            SELECT media_type, item_id FROM watchlist
            WHERE user_id=? AND status='fav' ORDER BY rowid DESC LIMIT 4
        """, (chat_id,)).fetchall()

        known_rows = con.execute("""
            SELECT media_type, item_id FROM watchlist WHERE user_id=?
            UNION
            SELECT media_type, item_id FROM user_ratings WHERE user_id=?
        """, (chat_id, chat_id)).fetchall()

    seeds = []

    for row in list(rated) + list(favs):
        key = (row["media_type"], row["item_id"])

        if key not in seeds:
            seeds.append(key)

    seeds = seeds[:4]

    if not seeds:
        send_message(
            chat_id,
            "✨ عشان أرشح لك أعمال تناسبك، قيّم أعمال 4 نجوم فأكثر "
            "أو أضف أعمال للمفضلة.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "recommendmenu"},
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]]}
        )
        return

    known = {(row["media_type"], row["item_id"]) for row in known_rows}
    scores = {}

    for media_type, item_id in seeds:
        result = tmdb(f"/{media_type}/{item_id}/recommendations")

        for item in result.get("results", []):
            key = (media_type, item.get("id"))

            if key in known or not item.get("id"):
                continue

            entry = scores.setdefault(key, {"count": 0, "item": item})
            entry["count"] += 1

    ranked = sorted(
        scores.items(),
        key=lambda pair: (
            pair[1]["count"],
            float(pair[1]["item"].get("vote_average", 0) or 0)
        ),
        reverse=True
    )[:8]

    if not ranked:
        send_message(
            chat_id,
            "ما لقيت ترشيحات جديدة حاليًا، جرّب بعد ما تضيف أعمال أكثر.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "recommendmenu"}
            ]]}
        )
        return

    buttons = []

    for (media_type, item_id), entry in ranked:
        item = entry["item"]
        title = get_title(item, media_type)
        rating = float(item.get("vote_average", 0) or 0)

        buttons.append([{
            "text": f"{title} ⭐ {rating:.1f}"[:60],
            "callback_data": f"item:{media_type}:{item_id}:recfor:0"
        }])

    buttons.append([
        {"text": "⬅️ رجوع", "callback_data": "recommendmenu"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        "✨ <b>مخصصة لك</b>\n\n"
        "اخترتها بناءً على أعمالك المفضلة والمقيّمة بدرجة عالية:",
        {"inline_keyboard": buttons}
    )

# ==================================================
# TRIVIA GAME
# ==================================================

QUIZ_STATE = {}
QUIZ_ROUNDS = 5


def new_quiz_question():
    for _ in range(4):
        result = tmdb("/movie/top_rated", {"page": random.randint(1, 10)})

        movies = [
            movie for movie in result.get("results", [])
            if movie.get("release_date") and movie.get("title")
        ]

        random.shuffle(movies)

        picked = []
        years = set()
        titles = set()

        for movie in movies:
            year = movie["release_date"][:4]

            if year in years or movie["title"] in titles:
                continue

            years.add(year)
            titles.add(movie["title"])
            picked.append(movie)

            if len(picked) == 4:
                break

        if len(picked) < 4:
            continue

        kind = random.choice(["oldest", "newest", "rated"])

        if kind == "oldest":
            text = "🎞 أي فيلم صدر أولًا؟"
            correct = min(range(4), key=lambda i: picked[i]["release_date"])
        elif kind == "newest":
            text = "🎞 أي فيلم هو الأحدث؟"
            correct = max(range(4), key=lambda i: picked[i]["release_date"])
        else:
            ratings = [float(m.get("vote_average", 0) or 0) for m in picked]

            if ratings.count(max(ratings)) > 1:
                continue

            text = "⭐ أي فيلم تقييمه الأعلى على TMDB؟"
            correct = ratings.index(max(ratings))

        explain = "\n".join(
            f"• {m['title']} — {m['release_date'][:4]} — "
            f"⭐ {float(m.get('vote_average', 0) or 0):.1f}"
            for m in picked
        )

        return {
            "text": text,
            "options": [m["title"] for m in picked],
            "correct": correct,
            "explain": explain,
            "answered": False
        }

    return None


def show_quiz_question(chat_id):
    state = QUIZ_STATE.get(chat_id)

    if not state:
        return

    question = new_quiz_question()

    if not question:
        send_message(chat_id, "تعذر تحميل سؤال حاليًا، جرّب بعد شوي.")
        return

    state["current"] = question
    clear_screen(chat_id)

    buttons = [
        [{"text": option[:60], "callback_data": f"quiz:pick:{index}"}]
        for index, option in enumerate(question["options"])
    ]

    buttons.append([{"text": "🏠 الرئيسية", "callback_data": "main_menu"}])

    send_message(
        chat_id,
        f"🎮 <b>تحدي المعلومات</b>\n"
        f"السؤال {state['n']} من {QUIZ_ROUNDS} · نقاطك: {state['score']}\n\n"
        f"{esc(question['text'])}",
        {"inline_keyboard": buttons}
    )


def handle_quiz_callback(chat_id, parts):
    action = parts[1] if len(parts) > 1 else "start"

    if action == "start":
        QUIZ_STATE[chat_id] = {"n": 1, "score": 0, "current": None}
        show_quiz_question(chat_id)
        return

    state = QUIZ_STATE.get(chat_id)

    if not state:
        QUIZ_STATE[chat_id] = {"n": 1, "score": 0, "current": None}
        show_quiz_question(chat_id)
        return

    if action == "pick" and len(parts) == 3 and parts[2].isdigit():
        question = state.get("current")

        if not question or question["answered"]:
            return

        question["answered"] = True
        chosen = int(parts[2])
        correct = question["correct"]

        if chosen == correct:
            state["score"] += 1
            verdict = "✅ إجابة صحيحة!"
        else:
            verdict = f"❌ غلط. الصح: {esc(question['options'][correct])}"

        next_label = "🏁 النتيجة" if state["n"] >= QUIZ_ROUNDS else "➡️ السؤال التالي"

        clear_screen(chat_id)

        send_message(
            chat_id,
            f"{verdict}\n\n{esc(question['explain'])}",
            {"inline_keyboard": [
                [{"text": next_label, "callback_data": "quiz:next"}],
                [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
            ]}
        )
        return

    if action == "next":
        question = state.get("current")

        if question and not question["answered"]:
            return

        if state["n"] >= QUIZ_ROUNDS:
            score = state["score"]
            QUIZ_STATE.pop(chat_id, None)

            if score == QUIZ_ROUNDS:
                comment = "🏆 ممتاز! أنت موسوعة سينمائية"
            elif score >= 3:
                comment = "👏 جميل، معلوماتك قوية"
            else:
                comment = "🎬 حاول مرة ثانية، تتحسن"

            clear_screen(chat_id)

            send_message(
                chat_id,
                f"🏁 <b>انتهى التحدي</b>\n\nنتيجتك: {score} من {QUIZ_ROUNDS}\n{comment}",
                {"inline_keyboard": [
                    [{"text": "🔄 جولة جديدة", "callback_data": "quiz:start"}],
                    [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
                ]}
            )
            return

        state["n"] += 1
        show_quiz_question(chat_id)

# ==================================================
# EXPORT LIST AS TEXT + BADGES
# ==================================================

def badge_for(watched_count):
    if watched_count >= 100:
        return "👑 أسطورة السينما"
    if watched_count >= 50:
        return "🎭 ناقد سينمائي"
    if watched_count >= 20:
        return "🎬 عاشق سينما"
    if watched_count >= 5:
        return "🍿 متفرج نشيط"
    return "🎞 مبتدئ"


def show_export_list(chat_id):
    clear_screen(chat_id)

    sections = [
        ("📌 أبغى أشوفه", "want"),
        ("✅ شاهدته", "watched"),
        ("❤️ المفضلة", "fav"),
    ]

    lines = ["📤 <b>قائمتي</b>\n"]
    lookups_left = 12
    any_items = False

    for label, status in sections:
        rows = get_watchlist(chat_id, status)[:15]

        if not rows:
            continue

        any_items = True
        lines.append(f"\n{label}")

        for row in rows:
            with db() as con:
                cached = con.execute("""
                    SELECT title FROM item_stats WHERE media_type=? AND item_id=?
                """, (row["media_type"], row["item_id"])).fetchone()

            if cached and cached["title"]:
                title = cached["title"]
            elif lookups_left > 0:
                lookups_left -= 1
                title = known_title(row["media_type"], row["item_id"])
            else:
                title = f"({media_label(row['media_type'])} #{row['item_id']})"

            rating = get_user_rating(chat_id, row["media_type"], row["item_id"])
            stars = (
                " " + "⭐" * rating["rating"]
                if rating and rating["rating"]
                else ""
            )

            lines.append(f"• {esc(title)}{stars}")

    if not any_items:
        send_message(
            chat_id,
            "قوائمك فاضية حاليًا.",
            {"inline_keyboard": [[
                {"text": "⬅️ رجوع", "callback_data": "watchmenu"}
            ]]}
        )
        return

    lines.append("\nانسخ القائمة وأرسلها لأي أحد 🎬")

    send_message(
        chat_id,
        "\n".join(lines)[:3900],
        {"inline_keyboard": [[
            {"text": "⬅️ رجوع", "callback_data": "watchmenu"},
            {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
        ]]}
    )

# ==================================================
# ROUTERS FOR THE NEW FEATURES
# ==================================================

def handle_more_callback(chat_id, data):
    parts = data.split(":")
    command = parts[0]

    if data == "daily":
        show_daily_pick(chat_id)
        return True

    if data == "recfor":
        show_personal_recs(chat_id)
        return True

    if data == "exportlist":
        show_export_list(chat_id)
        return True

    if command == "quiz":
        handle_quiz_callback(chat_id, parts)
        return True

    if command == "gb":
        action = parts[1] if len(parts) > 1 else "start"

        if action == "start":
            show_browse_start(chat_id)
        elif action == "t" and len(parts) == 3 and valid_media(parts[2]):
            show_browse_genres(chat_id, parts[2])
        elif (
            action == "l" and len(parts) == 5 and valid_media(parts[2])
            and parts[3].isdigit() and parts[4].isdigit()
        ):
            show_browse_list(chat_id, parts[2], int(parts[3]), int(parts[4]))
        else:
            show_browse_start(chat_id)

        return True

    if command == "dc":
        action = parts[1] if len(parts) > 1 else "menu"

        if (
            action == "l" and len(parts) == 4
            and parts[2].isdigit() and parts[3].isdigit()
        ):
            show_decade_list(chat_id, int(parts[2]), int(parts[3]))
        else:
            show_decades_menu(chat_id)

        return True

    return False


# ==================================================
# AUTOMATIC BACKUP + RESTORE (v5)
# ==================================================
# الفكرة: Render يمسح ملف القاعدة مع كل تحديث، فالبوت يرسل نسخة من القاعدة
# لمحادثة الأدمن ويثبتها، وعند التشغيل إذا كانت القاعدة فاضية يسترجعها تلقائيًا.

import shutil

BACKUP_FILENAME = "cinema_watch_backup.db"
BACKUP_LOCK = threading.Lock()
BACKUP_STATE = {"scheduled": False, "last_message_id": None}
PENDING_RESTORE = {}


def backup_chat_id():
    return min(ADMIN_IDS) if ADMIN_IDS else None


def database_is_empty():
    tables = [
        "custom_links", "bot_users", "watchlist",
        "user_ratings", "series_progress", "reminders", "feedback"
    ]

    try:
        with db() as con:
            for table in tables:
                row = con.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()

                if row["n"] > 0:
                    return False
    except Exception as e:
        print("database_is_empty error:", e)
        return False

    return True


def valid_backup_file(path):
    try:
        con = sqlite3.connect(path)

        try:
            integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
            names = {
                row[0] for row in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        finally:
            con.close()

        return integrity == "ok" and {"watchlist", "user_ratings"} <= names
    except Exception:
        return False


def send_document_multipart(chat_id, path, filename, caption):
    """يرفع ملف لتيليجرام ويرجع بيانات الرسالة (أو None)."""
    if not BOT_TOKEN:
        return None

    boundary = "----CinemaWatch" + os.urandom(8).hex()
    chunks = []

    def add_field(name, value):
        chunks.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )

    add_field("chat_id", chat_id)
    add_field("caption", caption)
    add_field("disable_notification", "true")

    with open(path, "rb") as file:
        content = file.read()

    chunks.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="document"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
    )
    chunks.append(content)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    request_obj = urllib.request.Request(
        f"{TELEGRAM_API}/sendDocument",
        data=b"".join(chunks),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )

    try:
        with urllib.request.urlopen(request_obj, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))

        if body.get("ok"):
            return body.get("result")
    except Exception as e:
        print("sendDocument error:", e)

    return None


def backup_database(reason="auto"):
    """يرسل نسخة من القاعدة لمحادثة الأدمن ويثبتها. يرجع True عند النجاح."""
    target = backup_chat_id()

    if not BOT_TOKEN or not target:
        return False

    if database_is_empty():
        return False

    with BACKUP_LOCK:
        temp_path = f"{DB_PATH}.backup.tmp"

        try:
            source = sqlite3.connect(DB_PATH, timeout=20)
            destination = sqlite3.connect(temp_path)

            try:
                source.backup(destination)
            finally:
                destination.close()
                source.close()

            caption = (
                "💾 نسخة احتياطية من بيانات CINEMA WATCH\n"
                f"{datetime.now().isoformat(timespec='seconds')} · {reason}\n\n"
                "لا تحذفها: البوت يسترجع منها تلقائيًا بعد أي تحديث."
            )

            message = send_document_multipart(
                target, temp_path, BACKUP_FILENAME, caption
            )

            if not message or not message.get("message_id"):
                return False

            message_id = message["message_id"]

            telegram_raw("pinChatMessage", {
                "chat_id": target,
                "message_id": message_id,
                "disable_notification": True
            })

            old_id = BACKUP_STATE["last_message_id"]

            if old_id and old_id != message_id:
                telegram_raw("deleteMessage", {
                    "chat_id": target,
                    "message_id": old_id
                })

            BACKUP_STATE["last_message_id"] = message_id
            return True
        except Exception as e:
            print("backup error:", e)
            return False
        finally:
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass


def schedule_backup(delay=300):
    """يجدول نسخة احتياطية بعد مهلة (دمج الطلبات المتقاربة في نسخة وحدة)."""
    if not BOT_TOKEN or not ADMIN_IDS:
        return

    if BACKUP_STATE["scheduled"]:
        return

    BACKUP_STATE["scheduled"] = True

    def run():
        BACKUP_STATE["scheduled"] = False

        try:
            backup_database("auto")
        except Exception as e:
            print("scheduled backup error:", e)

    timer = threading.Timer(delay, run)
    timer.daemon = True
    timer.start()


def download_telegram_file(file_id, destination):
    """ينزّل ملف من تيليجرام إلى destination. يرجع True عند النجاح."""
    info = telegram("getFile", {"file_id": file_id})
    file_path = (info.get("result") or {}).get("file_path")

    if not file_path:
        return False

    url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"

    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()

        if len(data) > 50 * 1024 * 1024:
            return False

        with open(destination, "wb") as file:
            file.write(data)

        return True
    except Exception as e:
        print("download error:", e)
        return False


def restore_from_file_id(file_id):
    """يستبدل القاعدة الحالية بنسخة من تيليجرام بعد التحقق منها."""
    temp_path = f"{DB_PATH}.restore.tmp"

    try:
        if not download_telegram_file(file_id, temp_path):
            return False

        if not valid_backup_file(temp_path):
            print("restore: invalid backup file")
            return False

        os.replace(temp_path, DB_PATH)

        init_db()
        init_extra_db()
        init_more_db()
        init_batch1_db()
        return True
    except Exception as e:
        print("restore error:", e)
        return False
    finally:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass


def restore_from_pinned_backup():
    """عند التشغيل: إذا القاعدة فاضية، يسترجع آخر نسخة مثبتة عند الأدمن."""
    try:
        target = backup_chat_id()

        if not BOT_TOKEN or not target:
            return False

        if not database_is_empty():
            return False

        chat = telegram("getChat", {"chat_id": target})
        pinned = (chat.get("result") or {}).get("pinned_message") or {}
        document = pinned.get("document") or {}

        if not str(document.get("file_name", "")).startswith("cinema_watch_backup"):
            print("restore: no pinned backup found")
            return False

        if restore_from_file_id(document.get("file_id")):
            BACKUP_STATE["last_message_id"] = pinned.get("message_id")
            print("restore: database restored from pinned backup")
            return True
    except Exception as e:
        print("restore_from_pinned_backup error:", e)

    return False

# ==================================================
# MANUAL RESTORE (ADMIN SENDS THE BACKUP FILE)
# ==================================================

def handle_document(message):
    chat_id = message.get("chat", {}).get("id")
    document = message.get("document") or {}
    file_name = str(document.get("file_name", ""))

    if not chat_id or not is_admin(chat_id):
        return

    if not file_name.endswith(".db"):
        send_message(chat_id, "أرسل ملف النسخة الاحتياطية (امتداده .db) لو تبغى تسترجعه.")
        return

    PENDING_RESTORE[chat_id] = document.get("file_id")

    send_message(
        chat_id,
        "⚠️ <b>استرجاع نسخة احتياطية</b>\n\n"
        "هذا يستبدل كل بيانات البوت الحالية (الروابط، القوائم، التقييمات) "
        "بمحتوى الملف.\n\nتأكيد؟",
        {"inline_keyboard": [
            [{"text": "✅ نعم، استرجع", "callback_data": "admin:restore"}],
            [{"text": "❌ إلغاء", "callback_data": "admin:menu"}]
        ]}
    )


def handle_backup_actions(chat_id, action):
    if action == "backup":
        if database_is_empty():
            send_message(chat_id, "ما فيه بيانات تستاهل النسخ حاليًا (القاعدة فاضية).")
        elif backup_database("يدوية"):
            send_message(
                chat_id,
                "✅ أرسلت لك النسخة الاحتياطية وثبّتها في هذي المحادثة."
            )
        else:
            send_message(chat_id, "❌ ما قدرت أرسل النسخة الاحتياطية، جرّب مرة ثانية.")

        return True

    if action == "restore":
        file_id = PENDING_RESTORE.pop(chat_id, None)

        if not file_id:
            send_message(chat_id, "ما فيه ملف جاهز للاسترجاع. أرسل ملف النسخة أول.")
        elif restore_from_file_id(file_id):
            send_message(
                chat_id,
                "✅ تم استرجاع النسخة الاحتياطية.",
                {"inline_keyboard": [[
                    {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
                ]]}
            )
        else:
            send_message(chat_id, "❌ الملف غير صالح أو فشل الاسترجاع. البيانات الحالية ما تغيّرت.")

        return True

    return False


# ==================================================
# BATCH 1: FAST WEBHOOK, FEEDBACK INBOX, ERROR LOG,
# SCHEDULED + SEGMENTED BROADCASTS, QUICK LINKS, CLEANUP (v6)
# ==================================================

from collections import deque
from concurrent.futures import ThreadPoolExecutor


def init_batch1_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                text TEXT,
                created TEXT,
                status TEXT DEFAULT 'new',
                reply TEXT DEFAULT ''
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS error_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                message TEXT,
                created TEXT
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS scheduled_broadcasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                text TEXT,
                segment TEXT,
                run_at TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)

        # Durable Telegram update inbox: survives process/service restarts.
        con.execute("""
            CREATE TABLE IF NOT EXISTS update_inbox (
                update_id INTEGER PRIMARY KEY,
                chat_id INTEGER NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                available_at REAL NOT NULL DEFAULT 0,
                lease_until REAL NOT NULL DEFAULT 0,
                received_at REAL NOT NULL,
                processed_at REAL
            )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_update_inbox_ready ON update_inbox(status, available_at, lease_until, update_id)")

        # Persistent sliding-window rate limiting shared by all Gunicorn workers.
        con.execute("""
            CREATE TABLE IF NOT EXISTS rate_limit_events (
                user_id INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_rate_limit_user_time ON rate_limit_events(user_id, created_at)")
        con.execute("""
            CREATE TABLE IF NOT EXISTS rate_limit_notices (
                user_id INTEGER PRIMARY KEY,
                last_notice REAL NOT NULL
            )
        """)

        # Cross-process per-chat lease prevents concurrent updates for one chat.
        con.execute("""
            CREATE TABLE IF NOT EXISTS update_chat_leases (
                chat_id INTEGER PRIMARY KEY,
                owner TEXT NOT NULL,
                lease_until REAL NOT NULL
            )
        """)


init_batch1_db()

QUICKADD_CANDIDATES = {}

# ==================================================
# FAST WEBHOOK (REPLY IMMEDIATELY, PROCESS IN BACKGROUND)
# ==================================================

# Durable update processing. Webhook requests are committed to SQLite before
# Telegram receives HTTP 200. Worker threads in every Gunicorn process compete
# for jobs using BEGIN IMMEDIATE + leases, so only one process owns a chat at a time.
UPDATE_WORKERS = max(1, min(int(os.getenv("UPDATE_WORKERS", "4")), 8))
UPDATE_LEASE_SECONDS = 600
UPDATE_POLL_SECONDS = 0.35
UPDATE_MAX_PENDING = max(100, min(int(os.getenv("UPDATE_MAX_PENDING", "5000")), 20000))
CHAT_LOCKS = {}
CHAT_LOCKS_GUARD = threading.Lock()
RATE_LIMIT_MAX = 5
RATE_LIMIT_WINDOW = 10
RATE_LIMIT_NOTICE = "⏳ كثرت الطلبات، انتظر ثواني وكمّل."


def update_chat_id(update):
    if "callback_query" in update:
        message = update["callback_query"].get("message") or {}
        return (message.get("chat") or {}).get("id")
    if "message" in update:
        return (update["message"].get("chat") or {}).get("id")
    return None


def update_user_id(update):
    for key in ("callback_query", "message"):
        part = update.get(key)
        if part:
            source = part.get("from") or {}
            if source.get("id"):
                return source["id"]
    return update_chat_id(update)


def chat_lock(chat_id):
    # Local lock is an additional guard; the database lease is cross-process.
    key = chat_id if chat_id is not None else 0
    with CHAT_LOCKS_GUARD:
        return CHAT_LOCKS.setdefault(key, threading.Lock())


def enqueue_update(update):
    """Atomically persist/dedupe an update. Returns 'queued', 'duplicate', or 'full'."""
    update_id = update.get("update_id")
    chat_id = update_chat_id(update)
    if type(update_id) is not int or update_id < 0 or type(chat_id) is not int:
        return "invalid"
    payload = json.dumps(update, ensure_ascii=False, separators=(",", ":"))
    now = time.time()
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        pending = con.execute(
            "SELECT COUNT(*) FROM update_inbox WHERE status IN ('pending','processing')"
        ).fetchone()[0]
        if pending >= UPDATE_MAX_PENDING:
            con.rollback()
            return "full"
        cur = con.execute("""
            INSERT OR IGNORE INTO update_inbox
            (update_id, chat_id, payload, status, received_at, available_at)
            VALUES (?, ?, ?, 'pending', ?, ?)
        """, (update_id, chat_id, payload, now, now))
        if cur.rowcount == 0:
            con.commit()
            return "duplicate"
        con.commit()
    return "queued"


def rate_limit_check(user_id, limit=None):
    """Persistent atomic sliding-window limiter shared by all service processes."""
    now = time.time()
    cutoff = now - RATE_LIMIT_WINDOW
    limit = RATE_LIMIT_MAX if limit is None else limit
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("DELETE FROM rate_limit_events WHERE created_at < ?", (cutoff - 60,))
        count = con.execute(
            "SELECT COUNT(*) FROM rate_limit_events WHERE user_id=? AND created_at>=?",
            (user_id, cutoff)
        ).fetchone()[0]
        if count < limit:
            con.execute("INSERT INTO rate_limit_events(user_id, created_at) VALUES (?, ?)", (user_id, now))
            con.commit()
            return True, False
        row = con.execute("SELECT last_notice FROM rate_limit_notices WHERE user_id=?", (user_id,)).fetchone()
        notify = not row or now - float(row[0]) >= RATE_LIMIT_WINDOW
        if notify:
            con.execute("""
                INSERT INTO rate_limit_notices(user_id, last_notice) VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET last_notice=excluded.last_notice
            """, (user_id, now))
        con.commit()
        return False, notify


def allow_update(update):
    user_id = update_user_id(update)
    if user_id is None:
        return False
    # Admins receive a higher ceiling, not an unlimited bypass.
    limit = 30 if user_id in ADMIN_IDS else RATE_LIMIT_MAX
    allowed, notify = rate_limit_check(user_id, limit=limit)
    if allowed:
        return True
    try:
        if "callback_query" in update:
            telegram("answerCallbackQuery", {
                "callback_query_id": update["callback_query"].get("id"),
                "text": RATE_LIMIT_NOTICE, "show_alert": False
            })
        elif notify:
            telegram("sendMessage", {
                "chat_id": update_chat_id(update) or user_id,
                "text": RATE_LIMIT_NOTICE
            })
    except Exception:
        print("Rate-limit notice failed.")
    return False


def claim_next_update(owner):
    now = time.time()
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        # Requeue expired work leases after a crashed worker.
        con.execute("""
            UPDATE update_inbox SET status='pending', lease_until=0, available_at=?
            WHERE status='processing' AND lease_until < ?
        """, (now, now))
        row = con.execute("""
            SELECT q.update_id, q.chat_id, q.payload
            FROM update_inbox q
            WHERE q.status='pending' AND q.available_at<=?
              AND NOT EXISTS (
                SELECT 1 FROM update_chat_leases l
                WHERE l.chat_id=q.chat_id AND l.lease_until>?
              )
            ORDER BY q.update_id LIMIT 1
        """, (now, now)).fetchone()
        if not row:
            con.commit()
            return None
        lease_until = now + UPDATE_LEASE_SECONDS
        con.execute("""
            INSERT INTO update_chat_leases(chat_id, owner, lease_until) VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET owner=excluded.owner, lease_until=excluded.lease_until
        """, (row["chat_id"], owner, lease_until))
        con.execute("""
            UPDATE update_inbox SET status='processing', attempts=attempts+1, lease_until=?
            WHERE update_id=? AND status='pending'
        """, (lease_until, row["update_id"]))
        con.commit()
        return dict(row)


def finish_update(update_id, chat_id, owner, success):
    now = time.time()
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        if success:
            con.execute("UPDATE update_inbox SET status='done', processed_at=?, lease_until=0 WHERE update_id=?", (now, update_id))
        else:
            con.execute("""
                UPDATE update_inbox SET status='pending', available_at=?, lease_until=0
                WHERE update_id=?
            """, (now + 5, update_id))
        con.execute("DELETE FROM update_chat_leases WHERE chat_id=? AND owner=?", (chat_id, owner))
        # Keep a bounded dedupe history; processed IDs remain durable for 30 days.
        con.execute("DELETE FROM update_inbox WHERE status='done' AND processed_at < ?", (now - 30 * 86400,))
        con.commit()


def update_worker_loop():
    owner = f"{os.getpid()}:{threading.get_ident()}"
    while True:
        try:
            job = claim_next_update(owner)
            if not job:
                time.sleep(UPDATE_POLL_SECONDS)
                continue
            success = False
            try:
                payload = json.loads(job["payload"])
                process_update(payload)
                success = True
            except Exception as exc:
                print("Durable update worker failed:", type(exc).__name__)
            finally:
                finish_update(job["update_id"], job["chat_id"], owner, success)
        except Exception as exc:
            print("Update queue error:", type(exc).__name__)
            time.sleep(1)


def start_update_workers():
    # Multiple processes may start workers; SQLite leases coordinate them.
    for _ in range(UPDATE_WORKERS):
        threading.Thread(target=update_worker_loop, daemon=True).start()


def process_update(update):
    with chat_lock(update_chat_id(update)):
        user_id = track_user(update)

        try:
            if user_id:
                try:
                    deliver_due_reminders(user_id)
                except Exception as reminder_error:
                    print("Reminder error:", reminder_error)

            try:
                run_due_broadcasts()
            except Exception as schedule_error:
                print("Schedule error:", schedule_error)

            if "callback_query" in update:
                handle_callback(update["callback_query"])

            elif "message" in update:
                if update["message"].get("document"):
                    handle_document(update["message"])
                else:
                    handle_message(update["message"])

        except Exception as e:
            # Keep exception details out of logs/Telegram alerts; upstream URLs
            # may contain API credentials. The exception class is safe to log.
            safe_error = type(e).__name__
            print("Update processing failed:", safe_error)
            report_error("Update", safe_error)

# ==================================================
# ERROR LOG
# ==================================================

def log_error_row(source, message):
    try:
        with db() as con:
            con.execute("""
                INSERT INTO error_log(source, message, created)
                VALUES (?, ?, ?)
            """, (
                str(source)[:60],
                str(message)[:1500],
                datetime.now().isoformat(timespec="seconds")
            ))

            con.execute("""
                DELETE FROM error_log
                WHERE id <= (SELECT MAX(id) FROM error_log) - 500
            """)
    except Exception as e:
        print("log_error_row failed:", e)


def show_error_log(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT source, message, created FROM error_log
            ORDER BY id DESC LIMIT 10
        """).fetchall()

    if not rows:
        text = "🧾 <b>سجل الأخطاء</b>\n\nما فيه أخطاء مسجلة ✅"
    else:
        lines = ["🧾 <b>آخر الأخطاء</b>\n"]

        for row in rows:
            snippet = str(row["message"]).replace("\n", " ")[:140]
            lines.append(
                f"• {esc(row['created'][5:16])} — {esc(row['source'])}: {esc(snippet)}"
            )

        text = "\n".join(lines)

    send_message(
        chat_id,
        text[:3900],
        {"inline_keyboard": [
            [{"text": "🗑 مسح السجل", "callback_data": "admin:errclear"}],
            [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
        ]}
    )

# ==================================================
# CLEANUP OF OLD DATA
# ==================================================

def cleanup_old_data():
    now = datetime.now()

    def days_ago(days):
        return (now - timedelta(days=days)).isoformat(timespec="seconds")

    counts = {}

    with db() as con:
        counts["سجل البحث"] = con.execute(
            "DELETE FROM search_log WHERE created < ?", (days_ago(90),)
        ).rowcount

        counts["سجل الأخطاء"] = con.execute(
            "DELETE FROM error_log WHERE created < ?", (days_ago(30),)
        ).rowcount

        counts["تذكيرات منتهية"] = con.execute(
            "DELETE FROM reminders WHERE notified=1 AND release_date < ?",
            ((date.today() - timedelta(days=30)).isoformat(),)
        ).rowcount

        counts["رسائل مجاب عليها"] = con.execute(
            "DELETE FROM feedback WHERE status != 'new' AND created < ?",
            (days_ago(180),)
        ).rowcount

        counts["مستخدمون حظروا البوت"] = con.execute(
            "DELETE FROM bot_users WHERE blocked=1 AND last_seen < ?",
            (days_ago(180),)
        ).rowcount

        counts["إعلانات منتهية"] = con.execute(
            "DELETE FROM scheduled_broadcasts WHERE status != 'pending' AND run_at < ?",
            (days_ago(30),)
        ).rowcount

    return counts

# ==================================================
# BROADCAST SEGMENTS
# ==================================================

BROADCAST_SEGMENTS = {
    "all": "👥 كل المستخدمين",
    "active": "🟢 النشطون (آخر 7 أيام)",
    "idle": "😴 الخاملون (أكثر من 14 يوم)",
    "trackers": "📍 اللي يتابعون مسلسلات",
}


def segment_user_ids(segment):
    today = date.today()

    with db() as con:
        if segment == "active":
            rows = con.execute("""
                SELECT user_id FROM bot_users
                WHERE blocked=0 AND substr(last_seen,1,10) >= ?
            """, ((today - timedelta(days=7)).isoformat(),)).fetchall()
        elif segment == "idle":
            rows = con.execute("""
                SELECT user_id FROM bot_users
                WHERE blocked=0 AND substr(last_seen,1,10) < ?
            """, ((today - timedelta(days=14)).isoformat(),)).fetchall()
        elif segment == "trackers":
            rows = con.execute("""
                SELECT user_id FROM bot_users
                WHERE blocked=0
                AND user_id IN (SELECT DISTINCT user_id FROM series_progress)
            """).fetchall()
        else:
            rows = con.execute(
                "SELECT user_id FROM bot_users WHERE blocked=0"
            ).fetchall()

    return [row["user_id"] for row in rows]


def run_broadcast_to(admin_id, text, ids):
    sent_count = 0
    failed = 0
    blocked_now = 0

    for user_id in ids:
        ok, code = telegram_raw("sendMessage", {
            "chat_id": user_id,
            "text": text,
            "disable_web_page_preview": True
        })

        if ok:
            sent_count += 1
        else:
            failed += 1

            if code == 403:
                blocked_now += 1

                try:
                    with db() as con:
                        con.execute(
                            "UPDATE bot_users SET blocked=1 WHERE user_id=?",
                            (user_id,)
                        )
                except Exception as e:
                    print("blocked update error:", e)

        time.sleep(0.06)

    telegram_raw("sendMessage", {
        "chat_id": admin_id,
        "text": (
            "📢 انتهى إرسال الإعلان\n\n"
            f"✅ وصل: {sent_count}\n"
            f"❌ فشل: {failed}\n"
            f"🚫 حظروا البوت: {blocked_now}"
        )
    })


def show_broadcast_segments(chat_id):
    draft = BROADCAST_DRAFT.get(chat_id)

    if not draft:
        send_message(chat_id, "ما فيه إعلان جاهز. ابدأ من «📢 إرسال إعلان».")
        return

    clear_screen(chat_id)

    buttons = [
        [{
            "text": f"{label} ({len(segment_user_ids(key))})",
            "callback_data": f"admin:seg:{key}"
        }]
        for key, label in BROADCAST_SEGMENTS.items()
    ]

    buttons.append([{"text": "❌ إلغاء", "callback_data": "admin:menu"}])

    send_message(
        chat_id,
        "📢 <b>لمن تبغى ترسل الإعلان؟</b>",
        {"inline_keyboard": buttons}
    )


def show_broadcast_preview(chat_id):
    draft = BROADCAST_DRAFT.get(chat_id)

    if not draft or not draft.get("segment"):
        show_broadcast_segments(chat_id)
        return

    clear_screen(chat_id)

    count = len(segment_user_ids(draft["segment"]))
    label = BROADCAST_SEGMENTS.get(draft["segment"], "")

    send_message(
        chat_id,
        "📢 <b>معاينة الإعلان:</b>\n\n"
        f"{esc(draft['text'])}\n\n"
        f"الفئة: {esc(label)}\n"
        f"سيُرسل إلى {count} مستخدم.",
        {"inline_keyboard": [
            [{"text": "✅ أرسل الآن", "callback_data": "admin:bcsend"}],
            [{"text": "🕒 جدولة لوقت لاحق", "callback_data": "admin:bcsched"}],
            [{"text": "🔁 غيّر الفئة", "callback_data": "admin:bcseg"}],
            [{"text": "❌ إلغاء", "callback_data": "admin:menu"}]
        ]}
    )


def show_schedule_options(chat_id):
    if not BROADCAST_DRAFT.get(chat_id):
        send_message(chat_id, "ما فيه إعلان جاهز للجدولة.")
        return

    clear_screen(chat_id)

    buttons = [
        [{"text": f"بعد {label}", "callback_data": f"admin:sch:{hours}"}]
        for hours, label in [
            (1, "ساعة"), (3, "3 ساعات"), (6, "6 ساعات"),
            (12, "12 ساعة"), (24, "24 ساعة")
        ]
    ]

    buttons.append([{"text": "⬅️ رجوع", "callback_data": "admin:seg:" + (
        BROADCAST_DRAFT[chat_id].get("segment") or "all"
    )}])

    send_message(
        chat_id,
        "🕒 <b>متى ترسل الإعلان؟</b>\n\n"
        "ملاحظة: إذا كان البوت نايم وقت الموعد، يُرسل أول ما يصحى.",
        {"inline_keyboard": buttons}
    )


def schedule_draft(chat_id, hours):
    draft = BROADCAST_DRAFT.pop(chat_id, None)

    if not draft or not draft.get("segment"):
        send_message(chat_id, "ما فيه إعلان جاهز للجدولة.")
        return

    run_at = (datetime.now() + timedelta(hours=hours)).isoformat(timespec="seconds")

    with db() as con:
        con.execute("""
            INSERT INTO scheduled_broadcasts(admin_id, text, segment, run_at, status)
            VALUES (?, ?, ?, ?, 'pending')
        """, (chat_id, draft["text"], draft["segment"], run_at))

    schedule_backup(20)
    clear_screen(chat_id)

    send_message(
        chat_id,
        f"🕒 تمت الجدولة: يُرسل بعد حوالي {hours} ساعة.",
        {"inline_keyboard": [
            [{"text": "📋 الإعلانات المجدولة", "callback_data": "admin:schl"}],
            [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
        ]}
    )


def run_due_broadcasts():
    now = datetime.now().isoformat(timespec="seconds")

    with db() as con:
        rows = con.execute("""
            SELECT id, admin_id, text, segment FROM scheduled_broadcasts
            WHERE status='pending' AND run_at <= ?
        """, (now,)).fetchall()

    for row in rows:
        with db() as con:
            cursor = con.execute("""
                UPDATE scheduled_broadcasts SET status='sent'
                WHERE id=? AND status='pending'
            """, (row["id"],))
            claimed = cursor.rowcount == 1

        if not claimed:
            continue

        ids = segment_user_ids(row["segment"])

        threading.Thread(
            target=run_broadcast_to,
            args=(row["admin_id"], row["text"], ids),
            daemon=True
        ).start()


def show_scheduled_list(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT id, text, segment, run_at FROM scheduled_broadcasts
            WHERE status='pending' ORDER BY run_at LIMIT 10
        """).fetchall()

    if not rows:
        send_message(
            chat_id,
            "ما فيه إعلانات مجدولة.",
            {"inline_keyboard": [[
                {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
            ]]}
        )
        return

    lines = ["🕒 <b>الإعلانات المجدولة</b>\n"]
    buttons = []

    for row in rows:
        snippet = row["text"].replace("\n", " ")[:50]
        label = BROADCAST_SEGMENTS.get(row["segment"], "")
        lines.append(f"#{row['id']} · {esc(row['run_at'][5:16])} · {esc(label)}\n{esc(snippet)}\n")

        buttons.append([{
            "text": f"🗑 إلغاء #{row['id']}",
            "callback_data": f"admin:schc:{row['id']}"
        }])

    buttons.append([{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}])

    send_message(
        chat_id,
        "\n".join(lines)[:3900],
        {"inline_keyboard": buttons}
    )

# ==================================================
# QUICK ADD LINK FROM THE "MISSING LINKS" LIST
# ==================================================

def insert_custom_link(kind, title, year, url):
    existing = (
        find_movie_url(title, year)
        if kind == "movie"
        else find_series_url(title)
    )

    if existing:
        return "exists"

    try:
        with db() as con:
            con.execute("""
                INSERT INTO custom_links(kind, title, year, url)
                VALUES (?, ?, ?, ?)
            """, (kind, title, year, url))
    except sqlite3.IntegrityError:
        return "exists"

    return "added"


def start_quick_add(chat_id, index):
    candidates = QUICKADD_CANDIDATES.get(chat_id, [])

    if index < 0 or index >= len(candidates):
        send_message(chat_id, "القائمة تغيّرت، افتح الإحصائيات من جديد.")
        return

    kind, title, year = candidates[index]
    year = year if kind == "movie" else ""

    PENDING_ACTION[chat_id] = {
        "type": "admin_quickadd",
        "kind": kind,
        "title": title,
        "year": year
    }

    clear_screen(chat_id)

    label = title + (f" ({year})" if year else "")

    send_message(
        chat_id,
        f"➕ أرسل رابط قناة <b>{esc(label)}</b> فقط:",
        {"inline_keyboard": [[
            {"text": "❌ إلغاء", "callback_data": "admin:stats"}
        ]]}
    )


def finish_quick_add(chat_id, pending, text):
    url = normalize_telegram_link(text)

    if not url:
        send_message(
            chat_id,
            "أرسل @username أو رابط يبدأ بـ https://t.me/ (بدون مسافات):",
            {"inline_keyboard": [[
                {"text": "❌ إلغاء", "callback_data": "admin:stats"}
            ]]}
        )
        return

    PENDING_ACTION.pop(chat_id, None)

    result = insert_custom_link(
        pending["kind"], pending["title"], pending["year"], url
    )
    publish_status = (
        publish_work_to_channel(pending["kind"], pending["title"], pending["year"])
        if result == "added" else "already_published"
    )

    schedule_backup(20)
    clear_screen(chat_id)

    label = pending["title"] + (f" ({pending['year']})" if pending["year"] else "")
    status = "✅ أضيف الرابط" if result == "added" else "⏭ موجود مسبقًا، ما تغيّر"

    if result == "added" and publish_status == "published":
        status += "\n📣 ونُشرت بطاقة العمل في القناة"
    elif result == "added" and publish_status not in ("disabled",):
        status += "\n⚠️ تعذّر نشر البطاقة تلقائيًا؛ تحقق من صلاحية البوت وتطابق العمل"

    send_message(
        chat_id,
        f"{status}: {esc(label)}",
        {"inline_keyboard": [
            [{"text": "📊 رجوع للإحصائيات", "callback_data": "admin:stats"}],
            [{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}]
        ]}
    )

# ==================================================
# FEEDBACK INBOX
# ==================================================

FEEDBACK_DAILY_LIMIT = 5


def start_feedback(chat_id):
    SEARCH_MODE[chat_id] = False
    PENDING_ACTION[chat_id] = {"type": "feedback"}
    clear_screen(chat_id)

    send_message(
        chat_id,
        "📩 <b>اقتراح / مشكلة</b>\n\n"
        "اكتب رسالتك برسالة وحدة، وتوصل للإدارة مباشرة.",
        {"inline_keyboard": [[
            {"text": "❌ إلغاء", "callback_data": "main_menu"}
        ]]}
    )


def save_feedback(chat_id, text):
    today = date.today().isoformat()

    with db() as con:
        used = con.execute("""
            SELECT COUNT(*) AS n FROM feedback
            WHERE user_id=? AND substr(created,1,10)=?
        """, (chat_id, today)).fetchone()["n"]

    if used >= FEEDBACK_DAILY_LIMIT:
        send_message(
            chat_id,
            "وصلت الحد اليومي للرسائل، جرّب بكرة 🙏",
            {"inline_keyboard": [[
                {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
            ]]}
        )
        return

    with db() as con:
        cursor = con.execute("""
            INSERT INTO feedback(user_id, text, created, status)
            VALUES (?, ?, ?, 'new')
        """, (chat_id, text[:1000], datetime.now().isoformat(timespec="seconds")))
        feedback_id = cursor.lastrowid

    for admin_id in ADMIN_IDS:
        telegram_raw("sendMessage", {
            "chat_id": admin_id,
            "text": f"📩 رسالة جديدة #{feedback_id}\nمن المستخدم: {chat_id}\n\n{text[:1000]}",
            "reply_markup": {"inline_keyboard": [[
                {"text": "💬 رد", "callback_data": f"admin:fbr:{feedback_id}"}
            ]]}
        })

    clear_screen(chat_id)

    send_message(
        chat_id,
        "✅ وصلت رسالتك للإدارة، وإذا احتجنا نرد عليك يوصلك الرد هنا.",
        {"inline_keyboard": [[
            {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
        ]]}
    )


def show_feedback_inbox(chat_id):
    clear_screen(chat_id)

    with db() as con:
        rows = con.execute("""
            SELECT id, text FROM feedback
            WHERE status='new' ORDER BY id DESC LIMIT 10
        """).fetchall()

    if not rows:
        send_message(
            chat_id,
            "📥 ما فيه رسائل جديدة ✅",
            {"inline_keyboard": [[
                {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
            ]]}
        )
        return

    buttons = [
        [{
            "text": f"#{row['id']} — {row['text'].replace(chr(10), ' ')[:35]}",
            "callback_data": f"admin:fbv:{row['id']}"
        }]
        for row in rows
    ]

    buttons.append([{"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}])

    send_message(
        chat_id,
        "📥 <b>الرسائل الجديدة</b>",
        {"inline_keyboard": buttons}
    )


def show_feedback_item(chat_id, feedback_id):
    clear_screen(chat_id)

    with db() as con:
        row = con.execute(
            "SELECT * FROM feedback WHERE id=?", (feedback_id,)
        ).fetchone()

    if not row:
        send_message(chat_id, "الرسالة غير موجودة.")
        return

    send_message(
        chat_id,
        f"📩 <b>رسالة #{row['id']}</b>\n"
        f"من المستخدم: {row['user_id']}\n"
        f"{esc(row['created'][:16])}\n\n{esc(row['text'])}",
        {"inline_keyboard": [
            [{"text": "💬 رد", "callback_data": f"admin:fbr:{row['id']}"}],
            [{"text": "✅ تمت (بدون رد)", "callback_data": f"admin:fbd:{row['id']}"}],
            [{"text": "⬅️ الرسائل", "callback_data": "admin:fb"}]
        ]}
    )


def start_admin_reply(chat_id, feedback_id):
    with db() as con:
        row = con.execute(
            "SELECT id FROM feedback WHERE id=?", (feedback_id,)
        ).fetchone()

    if not row:
        send_message(chat_id, "الرسالة غير موجودة.")
        return

    PENDING_ACTION[chat_id] = {"type": "admin_reply", "id": feedback_id}
    clear_screen(chat_id)

    send_message(
        chat_id,
        f"💬 اكتب ردك على الرسالة #{feedback_id}:",
        {"inline_keyboard": [[
            {"text": "❌ إلغاء", "callback_data": "admin:fb"}
        ]]}
    )


def finish_admin_reply(chat_id, pending, text):
    PENDING_ACTION.pop(chat_id, None)

    with db() as con:
        row = con.execute(
            "SELECT user_id FROM feedback WHERE id=?", (pending["id"],)
        ).fetchone()

    if not row:
        send_message(chat_id, "الرسالة غير موجودة.")
        return

    ok, code = telegram_raw("sendMessage", {
        "chat_id": row["user_id"],
        "text": f"📩 رد الإدارة على رسالتك:\n\n{text[:3000]}"
    })

    if ok:
        with db() as con:
            con.execute("""
                UPDATE feedback SET status='replied', reply=? WHERE id=?
            """, (text[:3000], pending["id"]))

        message = f"✅ وصل ردك للمستخدم (رسالة #{pending['id']})."
    else:
        message = "❌ ما قدرت أرسل الرد (ممكن المستخدم حظر البوت)."

    send_message(
        chat_id,
        message,
        {"inline_keyboard": [[
            {"text": "📥 الرسائل", "callback_data": "admin:fb"},
            {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
        ]]}
    )

# ==================================================
# ADMIN ROUTER (REPLACES THE PREVIOUS ONE)
# ==================================================

def handle_admin_more(chat_id, action, parts):
    if handle_backup_actions(chat_id, action):
        return True

    number = parts[2] if len(parts) == 3 and parts[2].isdigit() else None

    if action == "stats":
        show_admin_stats(chat_id)
        return True

    if action == "bc":
        PENDING_ACTION[chat_id] = {"type": "admin_broadcast"}
        SEARCH_MODE[chat_id] = False
        clear_screen(chat_id)

        send_message(
            chat_id,
            "📢 <b>إرسال إعلان</b>\n\n"
            "اكتب نص الإعلان برسالة وحدة، وبعدها تختار الفئة وتشوف معاينة.",
            {"inline_keyboard": [[
                {"text": "❌ إلغاء", "callback_data": "admin:menu"}
            ]]}
        )
        return True

    if action == "bcseg":
        show_broadcast_segments(chat_id)
        return True

    if action == "seg" and len(parts) == 3 and parts[2] in BROADCAST_SEGMENTS:
        draft = BROADCAST_DRAFT.get(chat_id)

        if not draft:
            send_message(chat_id, "ما فيه إعلان جاهز. ابدأ من «📢 إرسال إعلان».")
            return True

        draft["segment"] = parts[2]
        show_broadcast_preview(chat_id)
        return True

    if action == "bcsend":
        draft = BROADCAST_DRAFT.pop(chat_id, None)

        if not draft or not draft.get("segment"):
            send_message(chat_id, "ما فيه إعلان جاهز للإرسال.")
            return True

        ids = segment_user_ids(draft["segment"])

        threading.Thread(
            target=run_broadcast_to,
            args=(chat_id, draft["text"], ids),
            daemon=True
        ).start()

        clear_screen(chat_id)

        send_message(
            chat_id,
            f"⏳ بدأ إرسال الإعلان إلى {len(ids)} مستخدم.\n"
            "راح يوصلك تقرير لما ينتهي.",
            {"inline_keyboard": [[
                {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
            ]]}
        )
        return True

    if action == "bcsched":
        show_schedule_options(chat_id)
        return True

    if action == "sch" and number:
        schedule_draft(chat_id, int(number))
        return True

    if action == "schl":
        show_scheduled_list(chat_id)
        return True

    if action == "schc" and number:
        with db() as con:
            con.execute("""
                UPDATE scheduled_broadcasts SET status='cancelled'
                WHERE id=? AND status='pending'
            """, (int(number),))

        show_scheduled_list(chat_id)
        return True

    if action == "q" and number:
        start_quick_add(chat_id, int(number))
        return True

    if action == "fb":
        show_feedback_inbox(chat_id)
        return True

    if action == "fbv" and number:
        show_feedback_item(chat_id, int(number))
        return True

    if action == "fbr" and number:
        start_admin_reply(chat_id, int(number))
        return True

    if action == "fbd" and number:
        with db() as con:
            con.execute(
                "UPDATE feedback SET status='done' WHERE id=? AND status='new'",
                (int(number),)
            )

        show_feedback_inbox(chat_id)
        return True

    if action == "errors":
        show_error_log(chat_id)
        return True

    if action == "errclear":
        with db() as con:
            con.execute("DELETE FROM error_log")

        show_error_log(chat_id)
        return True

    if action == "cleanup":
        counts = cleanup_old_data()
        lines = ["🧹 <b>تم تنظيف البيانات القديمة</b>\n"]
        lines += [f"• {name}: {count}" for name, count in counts.items()]

        clear_screen(chat_id)

        send_message(
            chat_id,
            "\n".join(lines),
            {"inline_keyboard": [[
                {"text": "🛠 لوحة الأدمن", "callback_data": "admin:menu"}
            ]]}
        )
        return True

    return False

# ==================================================
# MESSAGE ROUTER (REPLACES THE PREVIOUS ONE)
# ==================================================

def handle_more_message(chat_id, text):
    if text.startswith("/start "):
        payload = text.split(" ", 1)[1].strip()

        show_main_menu(chat_id)

        if re.fullmatch(r"[mt]\d{1,9}", payload):
            media_type = "movie" if payload[0] == "m" else "tv"
            show_details(chat_id, media_type, int(payload[1:]), "search", 0)

        return True

    if text == "📩 اقتراح / مشكلة":
        start_feedback(chat_id)
        return True

    pending = PENDING_ACTION.get(chat_id)

    if not pending:
        return False

    kind = pending.get("type")

    if kind in ("feedback", "admin_reply", "admin_quickadd", "admin_broadcast"):
        if text in menu_button_texts() or text.startswith("/"):
            PENDING_ACTION.pop(chat_id, None)
            return False

    if kind == "feedback":
        PENDING_ACTION.pop(chat_id, None)
        save_feedback(chat_id, text)
        return True

    if kind in ("admin_reply", "admin_quickadd", "admin_broadcast"):
        if not is_admin(chat_id):
            PENDING_ACTION.pop(chat_id, None)
            return False

        if kind == "admin_reply":
            finish_admin_reply(chat_id, pending, text)
            return True

        if kind == "admin_quickadd":
            finish_quick_add(chat_id, pending, text)
            return True

        PENDING_ACTION.pop(chat_id, None)
        BROADCAST_DRAFT[chat_id] = {"text": text[:3500], "segment": None}
        show_broadcast_segments(chat_id)
        return True

    return False

# ==================================================
# BACKGROUND LOOP (SCHEDULED BROADCASTS + DAILY CLEANUP)
# ==================================================

def background_loop():
    time.sleep(30)
    last_cleanup = 0

    while True:
        try:
            run_due_broadcasts()
        except Exception as e:
            print("Scheduled broadcast error:", e)

        if time.time() - last_cleanup > 86400:
            try:
                cleanup_old_data()
            except Exception as e:
                print("Cleanup error:", e)

            last_cleanup = time.time()

        time.sleep(60)


if BOT_TOKEN:
    threading.Thread(target=background_loop, daemon=True).start()


# ==================================================
# CALLBACK HANDLER
# ==================================================

def handle_callback(callback):
    callback_id = callback.get("id")
    data = callback.get("data", "")
    message = callback.get("message", {})
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    actor_id = (callback.get("from") or {}).get("id")

    if not chat_id:
        answer_callback(callback_id)
        return

    # The bot's state is keyed by private chat ID. Ignore group callbacks to
    # prevent one group member from taking over another member's pending flow.
    if chat.get("type") != "private":
        answer_callback(callback_id, "استخدم البوت في المحادثة الخاصة.")
        return

    # Authorize admin callbacks by the actual Telegram user, not callback data.
    if data.startswith("admin:") and actor_id not in ADMIN_IDS:
        answer_callback(callback_id, "هذه الميزة للأدمن فقط.")
        return

    # إذا العمل ما له رابط مشاهدة، اعرض تنبيه.
    if data.startswith("watch:"):
        answer_callback(
            callback_id,
            "هذا العمل لسه ما توفّر للمشاهدة."
        )
        return

    # رسائل التأكيد (save / remind) تُرسل ردها الخاص، فلا نجيب عليها مرتين
    if not data.startswith(("save:", "remind:")):
        answer_callback(callback_id)

    if handle_extra_callback(chat_id, data):
        return

    if data == "main_menu":
        show_main_menu(chat_id)
        return

    if data == "search_again":
        start_search(chat_id)
        return

    if data == "watchmenu":
        show_watchlist_menu(chat_id)
        return

    if data == "recommendmenu":
        show_recommendation_menu(chat_id)
        return

    if data == "upcoming_menu":
        show_upcoming_menu(chat_id)
        return

    if data == "exclusive_menu":
        show_exclusive_menu(chat_id)
        return

    if data == "doomsday_menu":
        show_doomsday(chat_id)
        return

    if data.startswith("doom:"):
        _, index = data.split(":")
        show_doomsday_item(chat_id, int(index))
        return

    if data == "back_search":
        clear_screen(chat_id)
        results = LAST_SEARCH.get(chat_id, [])

        if not results:
            show_main_menu(chat_id)
            return

        buttons = search_buttons(results)

        buttons.append([
            {"text": "🔎 بحث جديد", "callback_data": "search_again"},
            {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
        ])

        send_message(
            chat_id,
            "🔎 <b>نتائج البحث السابقة:</b>",
            {"inline_keyboard": buttons}
        )
        return

    if data.startswith("top:"):
        _, media_type, page = data.split(":")
        show_top50(chat_id, media_type, int(page))
        return

    if data.startswith("exclusive:"):
        parts = data.split(":")

        if len(parts) == 3:
            show_exclusive_list(chat_id, parts[1], parts[2])

        return

    if data.startswith("item:"):
        parts = data.split(":")

        if len(parts) == 5:
            _, media_type, item_id, origin, page = parts

            show_details(
                chat_id,
                media_type,
                int(item_id),
                origin,
                int(page)
            )

        return

    if data.startswith("list:"):
        _, status = data.split(":")
        show_watchlist(chat_id, status)
        return

    if data.startswith("save:"):
        _, status, media_type, item_id = data.split(":")
        item_id = int(item_id)

        add_watchlist(chat_id, media_type, item_id, status)

        labels = {
            "want": "أضيف لقائمة أبغى أشوفه",
            "watched": "أضيف لقائمة شاهدته",
            "fav": "أضيف للمفضلة"
        }

        answer_callback(callback_id, labels.get(status, "تم الحفظ"))
        return

    if data.startswith("remove:"):
        _, media_type, item_id, status = data.split(":")
        remove_watchlist(chat_id, media_type, int(item_id))
        show_watchlist(chat_id, status)
        return

    if data.startswith("rating:"):
        _, media_type, item_id = data.split(":")
        show_rating_buttons(chat_id, media_type, int(item_id))
        return

    if data.startswith("rate:"):
        _, media_type, item_id, rating = data.split(":")
        save_user_rating(chat_id, media_type, int(item_id), int(rating))

        clear_screen(chat_id)

        send_message(
            chat_id,
            f"تم حفظ تقييمك: {'⭐' * int(rating)}",
            {"inline_keyboard": [[
                {
                    "text": "⬅️ العودة للعمل",
                    "callback_data": f"item:{media_type}:{item_id}:search:0"
                }
            ]]}
        )
        return

    if data.startswith("review:"):
        _, media_type, item_id = data.split(":")

        PENDING_ACTION[chat_id] = {
            "type": "review",
            "media_type": media_type,
            "item_id": int(item_id)
        }

        clear_screen(chat_id)

        send_message(
            chat_id,
            "📝 اكتب مراجعتك للعمل برسالة واحدة:"
        )
        return

    if data.startswith("similar:"):
        _, media_type, item_id = data.split(":")
        show_similar(chat_id, media_type, int(item_id))
        return

    if data == "myratings":
        show_my_ratings(chat_id)
        return

    if data.startswith("recommend:"):
        _, media_type, mode = data.split(":")
        show_recommendations(chat_id, media_type, mode)
        return

    if data.startswith("upcoming:"):
        _, media_type = data.split(":")
        show_upcoming(chat_id, media_type)
        return

    if data.startswith("remind:"):
        _, media_type, item_id = data.split(":")
        details = tmdb(f"/{media_type}/{item_id}")

        release_date = (
            details.get("release_date")
            if media_type == "movie"
            else details.get("first_air_date")
        )

        if release_date:
            add_reminder(
                chat_id,
                media_type,
                int(item_id),
                release_date
            )

            answer_callback(callback_id, "تم تسجيل طلب التذكير")
        else:
            answer_callback(callback_id, "موعد الإصدار غير متوفر")

        return

# ==================================================
# MESSAGE HANDLER
# ==================================================

def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    sender_id = (message.get("from") or {}).get("id")
    text = message.get("text", "")

    if not chat_id or not text:
        return

    # Private-chat-only: conversation state is keyed by chat_id, which equals
    # the user ID in private chats. This prevents shared group-session hijacks.
    if chat.get("type") != "private" or sender_id != chat_id:
        return

    # Explicit actor check for the administrative entry point.
    if text.split(" ", 1)[0].split("@", 1)[0] == "/admin" and sender_id not in ADMIN_IDS:
        send_message(chat_id, "هذه الميزة للأدمن فقط.")
        return

    if text == "/start":
        show_main_menu(chat_id)
        return

    if handle_extra_message(chat_id, text):
        return

    if chat_id in PENDING_ACTION:
        action = PENDING_ACTION.pop(chat_id)

        if action["type"] == "review":
            save_user_review(
                chat_id,
                action["media_type"],
                action["item_id"],
                text[:1000]
            )

            clear_screen(chat_id)

            send_message(
                chat_id,
                "📝 تم حفظ مراجعتك بنجاح.",
                {"inline_keyboard": [[
                    {
                        "text": "⬅️ العودة للعمل",
                        "callback_data": (
                            f"item:{action['media_type']}:"
                            f"{action['item_id']}:search:0"
                        )
                    }
                ]]}
            )
            return

    if text == "🔎 بحث":
        start_search(chat_id)
        return

    if text == "🔥 أفضل 50 فيلم":
        SEARCH_MODE[chat_id] = False
        show_top50(chat_id, "movie")
        return

    if text == "🔥 أفضل 50 مسلسل":
        SEARCH_MODE[chat_id] = False
        show_top50(chat_id, "tv")
        return

    if text == "✨ شاهد الحصري!":
        show_exclusive_menu(chat_id)
        return

    if text == "⚡ الطريق إلى Avengers: Doomsday":
        show_doomsday(chat_id)
        return

    if text == "📚 قائمتي":
        show_watchlist_menu(chat_id)
        return

    if text == "🎯 ترشيحات":
        show_recommendation_menu(chat_id)
        return

    if text == "📅 الإصدارات القادمة":
        show_upcoming_menu(chat_id)
        return

    if text == "📩 اقتراح / مشكلة":
        clear_screen(chat_id)

        send_message(
            chat_id,
            "📩 لإرسال اقتراح أو الإبلاغ عن مشكلة، تواصل مع إدارة البوت."
        )
        return

    if SEARCH_MODE.get(chat_id):
        SEARCH_MODE[chat_id] = False
        clear_screen(chat_id)

        telegram("deleteMessage", {
            "chat_id": chat_id,
            "message_id": message.get("message_id")
        })

        show_search_results(chat_id, text)
        return

    send_message(
        chat_id,
        "اختر خدمة من القائمة:",
        main_keyboard()
    )

# ==================================================
# WEBHOOK
# ==================================================

@app.route("/", methods=["GET"])
def home():
    return "CINEMA WATCH BOT IS RUNNING"


@app.route("/webhook", methods=["POST"])
def webhook():
    if not WEBHOOK_SECRET:
        return jsonify({"ok": False, "error": "webhook_not_configured"}), 503

    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(received.encode("utf-8"), WEBHOOK_SECRET.encode("utf-8")):
        return jsonify({"ok": False}), 403
    if not request.is_json:
        return jsonify({"ok": False, "error": "json_required"}), 415

    update = request.get_json(silent=True)
    if not isinstance(update, dict):
        return jsonify({"ok": False, "error": "invalid_update"}), 400
    update_id = update.get("update_id")
    if type(update_id) is not int or update_id < 0:
        return jsonify({"ok": False, "error": "invalid_update_id"}), 400

    message = update.get("message")
    callback = update.get("callback_query")
    if isinstance(message, dict):
        chat = message.get("chat") or {}
        sender = message.get("from") or {}
        if chat.get("type") != "private" or sender.get("id") != chat.get("id"):
            return jsonify({"ok": True})
    elif isinstance(callback, dict):
        callback_message = callback.get("message") or {}
        chat = callback_message.get("chat") or {}
        sender = callback.get("from") or {}
        if chat.get("type") != "private" or sender.get("id") != chat.get("id"):
            return jsonify({"ok": True})
    else:
        return jsonify({"ok": True})

    # Apply the persistent limiter before queue insertion so abusive traffic
    # cannot fill the durable inbox with work that will later be discarded.
    if not allow_update(update):
        return jsonify({"ok": True})

    try:
        result = enqueue_update(update)
    except sqlite3.Error:
        print("Webhook queue database error.")
        return jsonify({"ok": False, "error": "queue_unavailable"}), 503

    if result == "full":
        return jsonify({"ok": False, "error": "busy"}), 503
    if result == "invalid":
        return jsonify({"ok": False, "error": "invalid_update"}), 400
    # A duplicate is already persisted or completed; acknowledge safely.
    return jsonify({"ok": True})


# ==================================================
# WEBHOOK SETUP
# ==================================================

def setup_webhook():
    if not BOT_TOKEN or not WEBHOOK_URL or not WEBHOOK_SECRET:
        print("Webhook setup blocked: BOT_TOKEN, WEBHOOK_URL, and WEBHOOK_SECRET are required.")
        return

    # Telegram accepts 1-256 characters from this restricted character set.
    if not (1 <= len(WEBHOOK_SECRET) <= 256) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", WEBHOOK_SECRET
    ):
        print("Webhook setup blocked: WEBHOOK_SECRET has an invalid format.")
        return

    url = WEBHOOK_URL.rstrip("/") + "/webhook"

    result = telegram("setWebhook", {
        "url": url,
        "secret_token": WEBHOOK_SECRET,
        "allowed_updates": ["message", "callback_query"]
    })

    # Do not print the secret or full request details.
    if result.get("ok"):
        print("Webhook setup: successful.")
    else:
        print("Webhook setup: failed.")


restore_from_pinned_backup()
start_update_workers()
setup_webhook()

import os
import json
import html
import math
import random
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

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
OMDB_API_KEY = os.getenv("OMDB_API_KEY", "")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
TMDB_API = "https://api.themoviedb.org/3"
TMDB_IMAGE = "https://image.tmdb.org/t/p/w500"

DB_PATH = os.getenv("DB_PATH", "cinema_watch.db")

ACTIVE_MESSAGES = {}
SEARCH_MODE = {}
LAST_SEARCH = {}
PENDING_ACTION = {}

# ==================================================
# MOVIE WATCH CHANNELS
# Add movie channels as: ("Exact TMDB title", "year"): "https://t.me/..."
# ==================================================

MOVIE_WATCH_CHANNELS = {
    ("The Black Hole", "2008"): "https://t.me/theblackholemovie",
}

# ==================================================
# SERIES WATCH CHANNELS
# Keys must match the English title returned by TMDB.
# ==================================================

SERIES_WATCH_CHANNELS = {
    # Marvel series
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

    # Other series
    "Dexter: Resurrection": "https://t.me/dexterresurrection9",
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

LETTERBOXD_RATINGS = {
    # 157336: "4.3/5",
}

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

        con.execute("""CREATE TABLE IF NOT EXISTS bot_users (
            user_id INTEGER PRIMARY KEY, first_seen TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS admin_watch_links (
            media_type TEXT NOT NULL, title TEXT NOT NULL, year TEXT DEFAULT '', url TEXT NOT NULL,
            PRIMARY KEY(media_type, title, year)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS collections (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS collection_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, collection_id INTEGER NOT NULL,
            media_type TEXT NOT NULL, title TEXT NOT NULL,
            FOREIGN KEY(collection_id) REFERENCES collections(id) ON DELETE CASCADE
        )""")

        defaults = {
            "⚡ Road to Avengers: Doomsday": [
                ("movie", "X-Men"), ("movie", "X2"),
                ("movie", "Captain America: The First Avenger"),
                ("movie", "The Avengers"), ("movie", "Avengers: Infinity War"),
                ("movie", "Avengers: Endgame"), ("tv", "Loki"),
                ("movie", "Shang-Chi and the Legend of the Ten Rings"),
                ("movie", "Spider-Man: No Way Home"),
                ("movie", "Doctor Strange in the Multiverse of Madness"),
                ("movie", "Black Panther: Wakanda Forever"),
                ("movie", "Deadpool & Wolverine"), ("movie", "Thunderbolts*"),
                ("movie", "The Fantastic Four: First Steps")
            ],
            "🏜️ Road to Dune": [("movie", "Dune"), ("movie", "Dune: Part Two")],
            "⚡ Road to Harry Potter": [("movie", f"Harry Potter and the {x}") for x in [
                "Philosopher's Stone", "Chamber of Secrets", "Prisoner of Azkaban",
                "Goblet of Fire", "Order of the Phoenix", "Half-Blood Prince",
                "Deathly Hallows – Part 1", "Deathly Hallows – Part 2"]],
            "🌌 Road to Star Wars": [("movie", x) for x in [
                "Star Wars: Episode I - The Phantom Menace",
                "Star Wars: Episode II - Attack of the Clones",
                "Star Wars: Episode III - Revenge of the Sith",
                "Star Wars: Episode IV - A New Hope",
                "Star Wars: Episode V - The Empire Strikes Back",
                "Star Wars: Episode VI - Return of the Jedi"]]
        }
        for name, items in defaults.items():
            cur = con.execute("INSERT OR IGNORE INTO collections(name) VALUES(?)", (name,))
            row = con.execute("SELECT id FROM collections WHERE name=?", (name,)).fetchone()
            if row:
                for media_type, title in items:
                    con.execute("""INSERT INTO collection_items(collection_id,media_type,title)
                        SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM collection_items
                        WHERE collection_id=? AND media_type=? AND title=?)""",
                        (row["id"], media_type, title, row["id"], media_type, title))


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
    except Exception as e:
        print("Telegram error:", e)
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
            [{"text": "📚 قائمتي"},
             {"text": "🎯 ترشيحات"}],
            [{"text": "🗂️ القوائم السينمائية"}],
            [{"text": "🌙 وش تقترح لي الليلة؟"}],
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

    send_message(chat_id, "🔎 اكتب اسم الفيلم أو المسلسل بالإنجليزي:")


def search_tmdb(query):
    result = tmdb("/search/multi", {
        "query": query,
        "include_adult": "false",
        "page": 1
    })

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

    # Every work always gets a Watch button.
    # If no channel URL exists, the callback displays the unavailable message.
    if media_type == "movie":
        watch_url = get_admin_watch_link("movie", title, year) or MOVIE_WATCH_CHANNELS.get((title, year))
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
        watch_url = get_admin_watch_link("tv", title, "") or SERIES_WATCH_CHANNELS.get(title)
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
# CALLBACK HANDLER
# ==================================================

def handle_callback(callback):
    callback_id = callback.get("id")
    data = callback.get("data", "")
    message = callback.get("message", {})
    chat_id = message.get("chat", {}).get("id")

    if not chat_id:
        answer_callback(callback_id)
        return

    # Unavailable watch action: show an alert without changing the page.
    if data.startswith("watch:"):
        answer_callback(
            callback_id,
            "هذا العمل لسه ما توفّر للمشاهدة."
        )
        return

    answer_callback(callback_id)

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
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text", "")

    if not chat_id or not text:
        return

    if text == "/start":
        show_main_menu(chat_id)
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
    if WEBHOOK_SECRET:
        received = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        )

        if received != WEBHOOK_SECRET:
            return jsonify({"ok": False}), 403

    update = request.get_json(silent=True) or {}

    try:
        if "callback_query" in update:
            handle_callback(update["callback_query"])

        elif "message" in update:
            handle_message(update["message"])

    except Exception as e:
        print("Update error:", e)

    return jsonify({"ok": True})


# ==================================================
# WEBHOOK SETUP
# ==================================================

def setup_webhook():
    if not BOT_TOKEN or not WEBHOOK_URL or not WEBHOOK_SECRET:
        print("Webhook settings are incomplete.")
        return

    url = WEBHOOK_URL.rstrip("/") + "/webhook"

    result = telegram("setWebhook", {
        "url": url,
        "secret_token": WEBHOOK_SECRET,
        "allowed_updates": ["message", "callback_query"]
    })

    print("Webhook setup:", result)



# ==================================================
# COLLECTIONS, TONIGHT PICK & ADMIN PANEL (EXTENSION)
# ==================================================

ADMIN_PENDING = {}


def is_admin(user_id):
    return bool(ADMIN_ID) and str(user_id) == ADMIN_ID


def register_user(user_id):
    try:
        with db() as con:
            con.execute("INSERT OR IGNORE INTO bot_users(user_id) VALUES(?)", (int(user_id),))
    except Exception as e:
        print("User registration error:", e)


def get_admin_watch_link(media_type, title, year=""):
    try:
        with db() as con:
            row = con.execute("SELECT url FROM admin_watch_links WHERE media_type=? AND title=? AND year=?",
                              (media_type, title, year or "")).fetchone()
            return row["url"] if row else None
    except Exception:
        return None


def show_collections(chat_id):
    with db() as con:
        rows = con.execute("SELECT id,name FROM collections ORDER BY id").fetchall()
    buttons = [[{"text": row["name"], "callback_data": f"collection:{row['id']}"}] for row in rows]
    buttons.append([{"text": "🏠 الرئيسية", "callback_data": "main_menu"}])
    send_message(chat_id, "🗂️ <b>القوائم السينمائية</b>\n\nاختر السلسلة اللي تبغى تستعرض أعمالها:",
                 {"inline_keyboard": buttons})


def show_collection(chat_id, collection_id):
    with db() as con:
        col = con.execute("SELECT name FROM collections WHERE id=?", (collection_id,)).fetchone()
        items = con.execute("SELECT id,media_type,title FROM collection_items WHERE collection_id=? ORDER BY id",
                            (collection_id,)).fetchall()
    if not col:
        send_message(chat_id, "القائمة غير موجودة.")
        return
    buttons = []
    for item in items:
        label = "🎬" if item["media_type"] == "movie" else "📺"
        buttons.append([{"text": f"{label} {item['title']}",
                          "callback_data": f"collection_item:{item['media_type']}:{item['id']}"}])
    buttons.extend([[{"text": "⬅️ القوائم", "callback_data": "collections"}],
                    [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]])
    send_message(chat_id, f"🗂️ <b>{esc(col['name'])}</b>\n\nعدد الأعمال: {len(items)}",
                 {"inline_keyboard": buttons})


def show_collection_item(chat_id, media_type, item_row_id):
    with db() as con:
        row = con.execute("SELECT title FROM collection_items WHERE id=?", (item_row_id,)).fetchone()
    if not row:
        send_message(chat_id, "العمل غير موجود في القائمة.")
        return
    result = tmdb(f"/search/{media_type}", {"query": row["title"], "include_adult": "false"})
    found = result.get("results", [])
    if not found:
        send_message(chat_id, f"ما لقيت <b>{esc(row['title'])}</b> في TMDB حالياً.")
        return
    show_details(chat_id, media_type, int(found[0]["id"]), "collection", 0)


def tonight_pick(chat_id):
    # One recommendation only: a feature film (<=120 min) or a short TV series.
    choices = []
    movies = tmdb("/discover/movie", {"sort_by": "vote_average.desc", "vote_count.gte": 500,
                                      "with_runtime.lte": 120, "page": random.randint(1, 5)})
    tv = tmdb("/discover/tv", {"sort_by": "vote_average.desc", "vote_count.gte": 100,
                               "with_number_of_episodes.lte": 20, "page": random.randint(1, 5)})
    for item in movies.get("results", []):
        if item.get("poster_path"):
            choices.append(("movie", item))
    for item in tv.get("results", []):
        if item.get("poster_path"):
            choices.append(("tv", item))
    if not choices:
        send_message(chat_id, "ما قدرت أجيب ترشيح الليلة حالياً. جرّب بعد شوي.")
        return
    media_type, item = random.choice(choices)
    show_details(chat_id, media_type, int(item["id"]), "tonight", 0)


def admin_panel(chat_id):
    if not is_admin(chat_id):
        send_message(chat_id, "هذه اللوحة مخصصة للأدمن فقط.")
        return
    buttons = [
        [{"text": "➕ إضافة رابط مشاهدة", "callback_data": "adm:addlink"},
         {"text": "🗑 حذف رابط", "callback_data": "adm:dellink"}],
        [{"text": "➕ إنشاء قائمة", "callback_data": "adm:addcollection"},
         {"text": "🗑 حذف قائمة", "callback_data": "adm:delcollection"}],
        [{"text": "➕ إضافة عمل لقائمة", "callback_data": "adm:additem"},
         {"text": "🗑 حذف عمل من قائمة", "callback_data": "adm:delitem"}],
        [{"text": "📢 إرسال إعلان", "callback_data": "adm:broadcast"}],
        [{"text": "📊 الإحصائيات", "callback_data": "adm:stats"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]
    send_message(chat_id, "🛠️ <b>لوحة تحكم CINEMA WATCH</b>\nاختر العملية:", {"inline_keyboard": buttons})


def admin_prompt(chat_id, action, prompt):
    ADMIN_PENDING[chat_id] = action
    send_message(chat_id, prompt)


def handle_admin_callback(callback, chat_id, data):
    if not is_admin(chat_id):
        answer_callback(callback.get("id"), "غير مصرح لك باستخدام لوحة الأدمن")
        return True
    answer_callback(callback.get("id"))
    if data == "adm:stats":
        with db() as con:
            users = con.execute("SELECT COUNT(*) n FROM bot_users").fetchone()["n"]
            wants = con.execute("SELECT COUNT(*) n FROM watchlist WHERE status='want'").fetchone()["n"]
            watched = con.execute("SELECT COUNT(*) n FROM watchlist WHERE status='watched'").fetchone()["n"]
            links = con.execute("SELECT COUNT(*) n FROM admin_watch_links").fetchone()["n"]
            collections = con.execute("SELECT COUNT(*) n FROM collections").fetchone()["n"]
        send_message(chat_id, f"📊 <b>إحصائيات البوت</b>\nالمستخدمون: {users}\nقائمة المشاهدة: {wants}\nشاهدته: {watched}\nروابط الإدارة: {links}\nالقوائم: {collections}")
    elif data == "adm:addlink":
        admin_prompt(chat_id, "addlink", "أرسل البيانات بهذا التنسيق:\n<code>movie|اسم الفيلم|السنة|الرابط</code>\nأو للمسلسل:\n<code>tv|اسم المسلسل||الرابط</code>")
    elif data == "adm:dellink":
        admin_prompt(chat_id, "dellink", "أرسل نوع العمل ثم اسمه بهذا التنسيق:\n<code>movie|اسم الفيلم|السنة</code>\nأو\n<code>tv|اسم المسلسل|</code>")
    elif data == "adm:addcollection":
        admin_prompt(chat_id, "addcollection", "أرسل اسم القائمة الجديدة.")
    elif data == "adm:delcollection":
        admin_prompt(chat_id, "delcollection", "أرسل اسم القائمة المراد حذفها.")
    elif data == "adm:additem":
        admin_prompt(chat_id, "additem", "أرسل البيانات بهذا التنسيق:\n<code>اسم القائمة|movie أو tv|اسم العمل</code>")
    elif data == "adm:delitem":
        admin_prompt(chat_id, "delitem", "أرسل البيانات بهذا التنسيق:\n<code>اسم القائمة|اسم العمل</code>")
    elif data == "adm:broadcast":
        admin_prompt(chat_id, "broadcast", "أرسل نص الإعلان. سيتم إرساله لمستخدمي البوت المسجلين.")
    return True


def process_admin_message(chat_id, text):
    action = ADMIN_PENDING.pop(chat_id, None)
    if not action:
        return False
    try:
        with db() as con:
            if action == "addlink":
                parts = text.split("|", 3)
                if len(parts) != 4 or parts[0].strip() not in ("movie", "tv") or not parts[1].strip() or not parts[3].strip().startswith("https://t.me/"):
                    raise ValueError("التنسيق غير صحيح أو الرابط ليس رابط تيليجرام.")
                media, title, year, url = [x.strip() for x in parts]
                con.execute("INSERT OR REPLACE INTO admin_watch_links(media_type,title,year,url) VALUES(?,?,?,?)",
                            (media, title, year if media == "movie" else "", url))
                send_message(chat_id, "تم حفظ رابط المشاهدة.")
            elif action == "dellink":
                parts = text.split("|", 2)
                if len(parts) != 3:
                    raise ValueError("التنسيق غير صحيح.")
                con.execute("DELETE FROM admin_watch_links WHERE media_type=? AND title=? AND year=?",
                            (parts[0].strip(), parts[1].strip(), parts[2].strip()))
                send_message(chat_id, "تم حذف الرابط إذا كان موجوداً.")
            elif action == "addcollection":
                con.execute("INSERT INTO collections(name) VALUES(?)", (text.strip(),))
                send_message(chat_id, "تم إنشاء القائمة.")
            elif action == "delcollection":
                row = con.execute("SELECT id FROM collections WHERE name=?", (text.strip(),)).fetchone()
                if row:
                    con.execute("DELETE FROM collection_items WHERE collection_id=?", (row["id"],))
                    con.execute("DELETE FROM collections WHERE id=?", (row["id"],))
                send_message(chat_id, "تم حذف القائمة إذا كانت موجودة.")
            elif action == "additem":
                parts = text.split("|", 2)
                if len(parts) != 3 or parts[1].strip() not in ("movie", "tv"):
                    raise ValueError("التنسيق غير صحيح.")
                col = con.execute("SELECT id FROM collections WHERE name=?", (parts[0].strip(),)).fetchone()
                if not col:
                    raise ValueError("ما لقيت القائمة بهذا الاسم.")
                con.execute("INSERT INTO collection_items(collection_id,media_type,title) VALUES(?,?,?)",
                            (col["id"], parts[1].strip(), parts[2].strip()))
                send_message(chat_id, "تمت إضافة العمل للقائمة.")
            elif action == "delitem":
                parts = text.split("|", 1)
                if len(parts) != 2:
                    raise ValueError("التنسيق غير صحيح.")
                col = con.execute("SELECT id FROM collections WHERE name=?", (parts[0].strip(),)).fetchone()
                if col:
                    con.execute("DELETE FROM collection_items WHERE collection_id=? AND title=?",
                                (col["id"], parts[1].strip()))
                send_message(chat_id, "تم حذف العمل إذا كان موجوداً.")
            elif action == "broadcast":
                ids = [r["user_id"] for r in con.execute("SELECT user_id FROM bot_users").fetchall()]
                sent = 0
                for uid in ids:
                    result = telegram("sendMessage", {"chat_id": uid, "text": text[:4000], "parse_mode": "HTML", "disable_web_page_preview": True})
                    if result.get("ok"):
                        sent += 1
                send_message(chat_id, f"انتهى الإرسال. وصل الإعلان إلى {sent} من أصل {len(ids)} مستخدم.")
    except Exception as e:
        send_message(chat_id, f"تعذر تنفيذ العملية: {esc(e)}")
    return True


# Extend the existing handlers without removing their original features.
_base_handle_callback = handle_callback

def handle_callback(callback):
    data = callback.get("data", "")
    chat_id = callback.get("message", {}).get("chat", {}).get("id")
    if data.startswith("adm:") and chat_id is not None:
        handle_admin_callback(callback, chat_id, data)
        return
    if data == "collections" and chat_id is not None:
        answer_callback(callback.get("id")); show_collections(chat_id); return
    if data.startswith("collection:") and chat_id is not None:
        answer_callback(callback.get("id")); show_collection(chat_id, int(data.split(":", 1)[1])); return
    if data.startswith("collection_item:") and chat_id is not None:
        _, media_type, row_id = data.split(":", 2)
        answer_callback(callback.get("id")); show_collection_item(chat_id, media_type, int(row_id)); return
    return _base_handle_callback(callback)


_base_handle_message = handle_message

def handle_message(message):
    chat_id = message.get("chat", {}).get("id")
    text_value = message.get("text", "")
    if chat_id and text_value:
        register_user(chat_id)
        if text_value == "/admin":
            admin_panel(chat_id); return
        if chat_id in ADMIN_PENDING and is_admin(chat_id):
            process_admin_message(chat_id, text_value); return
        if text_value == "🗂️ القوائم السينمائية":
            show_collections(chat_id); return
        if text_value == "🌙 وش تقترح لي الليلة؟":
            tonight_pick(chat_id); return
    return _base_handle_message(message)

setup_webhook()

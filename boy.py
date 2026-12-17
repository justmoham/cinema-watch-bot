
import os
import json
import html
import math
import calendar
import urllib.parse
import urllib.request
import urllib.error
from datetime import date
from flask import Flask, request, jsonify

# =========================
# إعدادات البوت
# =========================

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
OMDB_API_KEY = os.getenv("OMDB_API_KEY", "")

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
TMDB_API = "https://api.themoviedb.org/3"
TMDB_IMAGE = "https://image.tmdb.org/t/p/w500"

# =========================
# بيانات البوت
# =========================

ACTIVE_MESSAGES = {}
SEARCH_MODE = {}
LAST_SEARCH = {}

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

# أضف تقييمات Letterboxd يدويًا هنا عند توفرها.
# المفتاح هو رقم TMDB للعمل، والقيمة هي التقييم.
LETTERBOXD_RATINGS = {
    # 157336: "4.3/5",
}

# =========================
# الاتصال بتيليجرام
# =========================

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
            result = json.loads(response.read().decode("utf-8"))
            return result
    except Exception as e:
        print("Telegram error:", e)
        return {}


def delete_message(chat_id, message_id):
    if not message_id:
        return

    telegram("deleteMessage", {
        "chat_id": chat_id,
        "message_id": message_id
    })


def clear_screen(chat_id):
    message_id = ACTIVE_MESSAGES.get(chat_id)

    if message_id:
        delete_message(chat_id, message_id)

    ACTIVE_MESSAGES.pop(chat_id, None)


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
    save_message(chat_id, result)

    if not result.get("ok"):
        return send_message(chat_id, caption, reply_markup)

    return result


def answer_callback(callback_id):
    telegram("answerCallbackQuery", {
        "callback_query_id": callback_id
    })


# =========================
# الاتصال بـ TMDB
# =========================

def tmdb(endpoint, params=None):
    if not TMDB_API_KEY:
        return {}

    params = params or {}
    params["api_key"] = TMDB_API_KEY
    params["language"] = "en-US"

    query = urllib.parse.urlencode(params)
    url = f"{TMDB_API}{endpoint}?{query}"

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "CinemaWatchBot/1.0"}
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
    if media_type == "movie":
        release = item.get("release_date", "")
    else:
        release = item.get("first_air_date", "")

    return release[:4] if release else "غير معروف"


def arabic_title(title):
    return ARABIC_NAMES.get(title, "غير متوفر")


def escape_text(value):
    return html.escape(str(value or ""))


def media_label(media_type):
    return "فيلم" if media_type == "movie" else "مسلسل"


# =========================
# القائمة الرئيسية
# =========================

def main_keyboard():
    return {
        "keyboard": [
            [{"text": "🔎 بحث"}],
            [{"text": "🔥 أفضل 50 فيلم"}],
            [{"text": "🔥 أفضل 50 مسلسل"}],
            [{"text": "✨ شاهد الحصري!"}],
            [{"text": "📩 اقتراح / مشكلة"}]
        ],
        "resize_keyboard": True
    }


def show_main_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    clear_screen(chat_id)

    send_message(
        chat_id,
        "🎬 <b>CINEMA WATCH</b>\n\n"
        "اختر الخدمة اللي تبغاها من القائمة:",
        main_keyboard()
    )


# =========================
# البحث
# =========================

def start_search(chat_id):
    SEARCH_MODE[chat_id] = True
    clear_screen(chat_id)

    send_message(
        chat_id,
        "🔎 اكتب اسم الفيلم أو المسلسل بالإنجليزي:"
    )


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
            "id": item.get("id"),
            "media_type": media_type,
            "title": get_title(item, media_type),
            "year": get_year(item, media_type),
            "rating": item.get("vote_average", 0)
        })

    return items[:10]


def show_search_results(chat_id, query):
    clear_screen(chat_id)

    results = search_tmdb(query)
    LAST_SEARCH[chat_id] = results

    if not results:
        send_message(
            chat_id,
            "ما لقيت نتائج مطابقة.\n"
            "جرّب تكتب الاسم بطريقة ثانية.",
            {
                "inline_keyboard": [
                    [{"text": "🔎 بحث جديد", "callback_data": "search_again"}],
                    [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
                ]
            }
        )
        return

    buttons = []

    for item in results:
        title = item["title"]
        arabic = arabic_title(title)
        label = f"{title} ({arabic})" if arabic != "غير متوفر" else title

        buttons.append([{
            "text": f"{label} · {item['year']}",
            "callback_data": (
                f"item:{item['media_type']}:{item['id']}:search:0"
            )
        }])

    buttons.append([
        {"text": "🔎 بحث جديد", "callback_data": "search_again"},
        {"text": "🏠 الرئيسية", "callback_data": "main_menu"}
    ])

    send_message(
        chat_id,
        f"🔎 نتائج البحث عن: <b>{escape_text(query)}</b>\n\n"
        "اختر العمل:",
        {"inline_keyboard": buttons}
    )


# =========================
# أفضل 50 فيلم ومسلسل
# =========================

def get_top50(media_type):
    endpoint = (
        "/movie/top_rated"
        if media_type == "movie"
        else "/tv/top_rated"
    )

    vote_minimum = 500 if media_type == "movie" else 200

    items = []

    for page in range(1, 4):
        result = tmdb(endpoint, {
            "page": page,
            "vote_count.gte": vote_minimum
        })

        items.extend(result.get("results", []))

    return items[:50]


def show_top50(chat_id, media_type, page=1):
    clear_screen(chat_id)

    items = get_top50(media_type)

    if not items:
        send_message(
            chat_id,
            "تعذر تحميل القائمة. تأكد من إعداد TMDB_API_KEY."
        )
        return

    start = (page - 1) * 10
    selected = items[start:start + 10]

    title = "أفضل 50 فيلم" if media_type == "movie" else "أفضل 50 مسلسل"

    buttons = []

    for index, item in enumerate(selected, start=start + 1):
        name = get_title(item, media_type)
        rating = item.get("vote_average", 0)

        buttons.append([{
            "text": f"{index}. {name} ⭐ {rating:.1f}",
            "callback_data": (
                f"item:{media_type}:{item['id']}:top:{page}"
            )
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
        f"🔥 <b>{title}</b>\n"
        f"الصفحة {page} من 5\n\n"
        "اختر العمل لعرض تفاصيله:",
        {"inline_keyboard": buttons}
    )


# =========================
# شاهد الحصري
# =========================

def five_months_ago():
    today = date.today()

    month = today.month - 5
    year = today.year

    while month <= 0:
        month += 12
        year -= 1

    day = min(today.day, calendar.monthrange(year, month)[1])

    return date(year, month, day).isoformat()


def get_recent_exclusives(media_type):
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
        (float(x.get("popularity", 0)) for x in items),
        default=1
    ) or 1

    max_votes = max(
        (int(x.get("vote_count", 0)) for x in items),
        default=1
    ) or 1

    for item in items:
        popularity = float(item.get("popularity", 0))
        rating = float(item.get("vote_average", 0))
        votes = int(item.get("vote_count", 0))

        popularity_score = popularity / max_popularity
        rating_score = rating / 10
        votes_score = math.log1p(votes) / math.log1p(max_votes)

        item["_exclusive_score"] = (
            popularity_score * 0.50
            + rating_score * 0.35
            + votes_score * 0.15
        )

    items.sort(
        key=lambda x: x["_exclusive_score"],
        reverse=True
    )

    # إزالة التكرار
    unique = {}
    for item in items:
        unique[item["id"]] = item

    return list(unique.values())[:10]


def show_exclusive_menu(chat_id):
    SEARCH_MODE[chat_id] = False
    clear_screen(chat_id)

    buttons = [
        [{"text": "🎬 أحدث الأفلام", "callback_data": "exclusive:movie"}],
        [{"text": "📺 أحدث المسلسلات", "callback_data": "exclusive:tv"}],
        [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
    ]

    send_message(
        chat_id,
        "✨ <b>شاهد الحصري!</b>\n\n"
        "أعمال صدرت خلال آخر خمسة أشهر، "
        "مرتبة بمزيج من الشعبية والتقييم وعدد المصوتين.\n\n"
        "اختر التصنيف:",
        {"inline_keyboard": buttons}
    )


def show_exclusive_list(chat_id, media_type):
    clear_screen(chat_id)

    items = get_recent_exclusives(media_type)

    if not items:
        send_message(
            chat_id,
            "ما قدرت أجيب أعمال حاليًا.\n"
            "جرّب مرة ثانية بعد قليل."
        )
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

    send_message(
        chat_id,
        f"✨ <b>شاهد الحصري | {label}</b>\n\n"
        f"أفضل {len(items)} أعمال من آخر خمسة أشهر:",
        {"inline_keyboard": buttons}
    )


# =========================
# تقييم IMDb وLetterboxd
# =========================

def get_imdb_rating(imdb_id):
    if not OMDB_API_KEY:
        return "غير مضبوط"

    if not imdb_id:
        return "غير متوفر"

    params = urllib.parse.urlencode({
        "i": imdb_id,
        "apikey": OMDB_API_KEY
    })

    url = f"https://www.omdbapi.com/?{params}"

    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        rating = data.get("imdbRating")

        if rating and rating != "N/A":
            return rating + "/10"

    except Exception as e:
        print("OMDb error:", e)

    return "غير متوفر"


def get_letterboxd_rating(tmdb_id):
    return LETTERBOXD_RATINGS.get(tmdb_id, "غير متوفر حاليًا")


# =========================
# تفاصيل الفيلم أو المسلسل
# =========================

def show_details(chat_id, media_type, item_id, origin="search", page=0):
    clear_screen(chat_id)

    endpoint = f"/{media_type}/{item_id}"

    details = tmdb(endpoint, {
        "append_to_response": "external_ids"
    })

    if not details or not details.get("id"):
        send_message(chat_id, "تعذر تحميل تفاصيل العمل.")
        return

    title = get_title(details, media_type)
    arabic = arabic_title(title)
    year = get_year(details, media_type)

    rating = float(details.get("vote_average", 0))
    votes = details.get("vote_count", 0)

    overview = details.get("overview") or "لا يوجد وصف متاح."
    poster = details.get("poster_path")

    external_ids = details.get("external_ids", {})
    imdb_id = external_ids.get("imdb_id")

    imdb_rating = get_imdb_rating(imdb_id)
    letterboxd_rating = get_letterboxd_rating(item_id)

    display_name = (
        f"{escape_text(title)} ({escape_text(arabic)})"
        if arabic != "غير متوفر"
        else escape_text(title)
    )

    caption = (
        f"🎬 <b>{display_name}</b>\n\n"
        f"📅 السنة: {year}\n"
        f"🎭 النوع: {media_label(media_type)}\n\n"
        f"⭐ TMDB: {rating:.1f}/10\n"
        f"⭐ IMDb: {escape_text(imdb_rating)}\n"
        f"⭐ Letterboxd: {escape_text(letterboxd_rating)}\n"
        f"👥 عدد المصوتين: {votes:,}\n\n"
        f"📝 <b>القصة:</b>\n{escape_text(overview)}"
    )

    if origin == "top":
        back_data = f"top:{media_type}:{page}"
        back_text = "⬅️ رجوع للقائمة"
    elif origin == "exclusive":
        back_data = f"exclusive:{media_type}"
        back_text = "⬅️ رجوع للحصري"
    else:
        back_data = "back_search"
        back_text = "⬅️ رجوع للنتائج"

    keyboard = {
        "inline_keyboard": [
            [{"text": back_text, "callback_data": back_data}],
            [{"text": "🏠 الرئيسية", "callback_data": "main_menu"}]
        ]
    }

    if poster:
        send_photo(
            chat_id,
            TMDB_IMAGE + poster,
            caption,
            keyboard
        )
    else:
        send_message(chat_id, caption, keyboard)


# =========================
# معالجة الأزرار
# =========================

def handle_callback(callback):
    callback_id = callback.get("id")
    data = callback.get("data", "")
    message = callback.get("message", {})
    chat = message.get("chat", {})
    chat_id = chat.get("id")

    if not chat_id:
        answer_callback(callback_id)
        return

    answer_callback(callback_id)

    if data == "main_menu":
        show_main_menu(chat_id)
        return

    if data == "search_again":
        start_search(chat_id)
        return

    if data == "back_search":
        clear_screen(chat_id)

        results = LAST_SEARCH.get(chat_id, [])

        if not results:
            show_main_menu(chat_id)
            return

        buttons = []

        for item in results:
            name = item["title"]
            arabic = arabic_title(name)
            label = (
                f"{name} ({arabic})"
                if arabic != "غير متوفر"
                else name
            )

            buttons.append([{
                "text": f"{label} · {item['year']}",
                "callback_data": (
                    f"item:{item['media_type']}:{item['id']}:search:0"
                )
            }])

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

        if len(parts) == 2 and parts[1] in ["movie", "tv"]:
            show_exclusive_list(chat_id, parts[1])
        return

    if data == "exclusive_menu":
        show_exclusive_menu(chat_id)
        return

    if data.startswith("item:"):
        parts = data.split(":")

        if len(parts) != 5:
            return

        _, media_type, item_id, origin, page = parts

        show_details(
            chat_id,
            media_type,
            int(item_id),
            origin,
            int(page)
        )
        return


# =========================
# معالجة الرسائل
# =========================

def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "")

    if not chat_id or not text:
        return

    if text == "/start":
        show_main_menu(chat_id)
        return

    if text == "🔎 بحث":
        start_search(chat_id)
        return

    if text == "🔥 أفضل 50 فيلم":
        SEARCH_MODE[chat_id] = False
        show_top50(chat_id, "movie", 1)
        return

    if text == "🔥 أفضل 50 مسلسل":
        SEARCH_MODE[chat_id] = False
        show_top50(chat_id, "tv", 1)
        return

    if text == "✨ شاهد الحصري!":
        SEARCH_MODE[chat_id] = False
        show_exclusive_menu(chat_id)
        return

    if text == "📩 اقتراح / مشكلة":
        SEARCH_MODE[chat_id] = False
        clear_screen(chat_id)

        send_message(
            chat_id,
            "📩 لإرسال اقتراح أو الإبلاغ عن مشكلة، "
            "تواصل مع إدارة البوت."
        )
        return

    if SEARCH_MODE.get(chat_id):
        SEARCH_MODE[chat_id] = False

        # محاولة حذف رسالة البحث ورسالة المستخدم
        clear_screen(chat_id)
        delete_message(chat_id, message.get("message_id"))

        show_search_results(chat_id, text)
        return

    send_message(
        chat_id,
        "اختر خدمة من القائمة أو اضغط 🔎 بحث.",
        main_keyboard()
    )


# =========================
# Webhook
# =========================

@app.route("/", methods=["GET"])
def home():
    return "CINEMA WATCH BOT IS RUNNING"


@app.route("/webhook", methods=["POST"])
def webhook():
    if WEBHOOK_SECRET:
        received_secret = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        )

        if received_secret != WEBHOOK_SECRET:
            return jsonify({"ok": False}), 403

    update = request.get_json(silent=True) or {}

    if "callback_query" in update:
        handle_callback(update["callback_query"])

    elif "message" in update:
        handle_message(update["message"])

    return jsonify({"ok": True})


# =========================
# تفعيل Webhook تلقائيًا
# =========================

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


setup_webhook()

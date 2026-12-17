
import os
import json
import html
import urllib.request
import urllib.parse
from flask import Flask, request

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
TMDB_API_KEY = os.getenv("TMDB_API_KEY")

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

ARABIC_NAMES = {
    "Interstellar": "إنترستيلر",
    "Inception": "إنسبشن",
    "The Dark Knight": "ذا دارك نايت",
    "Avatar": "أفاتار",
    "Titanic": "تايتانيك",
    "Joker": "جوكر",
    "Oppenheimer": "أوبنهايمر",
    "Dune": "ديون",
}

TOP50_FILMS = [
    "Harakiri",
    "The Human Condition III: A Soldier's Prayer",
    "12 Angry Men",
    "Come and See",
    "High and Low",
    "Seven Samurai",
    "The Shawshank Redemption",
    "The Godfather Part II",
    "The Human Condition I: No Greater Love",
    "City of God",
    "The Lord of the Rings: The Return of the King",
    "Schindler's List",
    "Yi Yi",
    "Cinema Paradiso",
    "Ikiru",
    "The Good, the Bad and the Ugly",
    "Parasite",
    "The Godfather",
    "Ran",
    "Le Trou",
    "La Haine",
    "Autumn Sonata",
    "The Dark Knight",
    "The Human Condition II: Road to Eternity",
    "A Brighter Summer Day",
    "Grave of the Fireflies",
    "The End of Evangelion",
    "The Battle of Algiers",
    "I Am Cuba",
    "The Cranes Are Flying",
    "GoodFellas",
    "Interstellar",
    "There Will Be Blood",
    "Incendies",
    "La Bola Negra",
    "It's a Wonderful Life",
    "Woman in the Dunes",
    "Paths of Glory",
    "The Lord of the Rings: The Two Towers",
    "Andrei Rublev",
    "The Ascent",
    "Sunset Boulevard",
    "Apocalypse Now",
    "Spirited Away",
    "The Apartment",
    "Portrait of a Lady on Fire",
    "Tokyo Story",
    "Lawrence of Arabia",
    "Memories of Murder",
    "Whiplash"
]


def telegram(method, data):
    url = f"{TELEGRAM_API}/{method}"
    body = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def tmdb(path, params=None):
    params = dict(params or {})
    params["api_key"] = TMDB_API_KEY

    url = f"https://api.themoviedb.org/3/{path}?"
    url += urllib.parse.urlencode(params)

    with urllib.request.urlopen(url, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id, text, keyboard=None):
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }

    if keyboard:
        data["reply_markup"] = keyboard

    telegram("sendMessage", data)


def search_movies(query):
    data = tmdb("search/multi", {
        "query": query,
        "language": "en-US",
        "include_adult": "false"
    })

    return [
        item for item in data.get("results", [])
        if item.get("media_type") in ["movie", "tv"]
    ][:8]


def get_arabic_name(title, media_type, item_id):
    if title in ARABIC_NAMES:
        return ARABIC_NAMES[title]

    category = "movie" if media_type == "movie" else "tv"

    try:
        data = tmdb(
            f"{category}/{item_id}",
            {"language": "ar-SA"}
        )

        return data.get("title") or data.get("name") or title

    except Exception:
        return title


def get_arabic_poster(category, item_id):
    try:
        images = tmdb(
            f"{category}/{item_id}/images",
            {"include_image_language": "ar,en,null"}
        )

        posters = images.get("posters", [])

        for poster in posters:
            if poster.get("iso_639_1") == "ar":
                return poster.get("file_path")

        for poster in posters:
            if poster.get("iso_639_1") == "en":
                return poster.get("file_path")

        if posters:
            return posters[0].get("file_path")

    except Exception as error:
        print("Poster error:", error)

    return None


def show_results(chat_id, query):
    results = search_movies(query)

    if not results:
        send_message(chat_id, "ما لقيت نتائج. جرّب اسم ثاني.")
        return

    buttons = []

    for item in results:
        media_type = item["media_type"]
        title = item.get("title") or item.get("name") or "Unknown"
        item_id = item["id"]

        arabic_name = get_arabic_name(
            title, media_type, item_id
        )

        buttons.append([{
            "text": f"{title} ({arabic_name})"[:60],
            "callback_data": f"select:{media_type}:{item_id}"
        }])

    send_message(
        chat_id,
        "🔎 <b>نتائج البحث:</b>\n\nاختر العمل اللي تبحث عنه:",
        {"inline_keyboard": buttons}
    )


def show_top50(chat_id):
    buttons = []

    for index, title in enumerate(TOP50_FILMS):
        buttons.append([{
            "text": f"{index + 1}. {title}",
            "callback_data": f"top50:{index}"
        }])

    send_message(
        chat_id,
        "🔥 <b>أفضل 50 فيلم على Letterboxd</b>\n\n"
        "مرتبة حسب القائمة الرسمية. اختر الفيلم:",
        {"inline_keyboard": buttons}
    )


def show_details(chat_id, media_type, item_id):
    category = "movie" if media_type == "movie" else "tv"

    english = tmdb(
        f"{category}/{item_id}",
        {"language": "en-US"}
    )

    arabic = tmdb(
        f"{category}/{item_id}",
        {"language": "ar-SA"}
    )

    title = (
        english.get("title")
        or english.get("name")
        or "Unknown"
    )

    arabic_title = ARABIC_NAMES.get(
        title,
        arabic.get("title") or arabic.get("name") or title
    )

    date = (
        english.get("release_date")
        or english.get("first_air_date")
        or "Unknown"
    )

    rating = english.get("vote_average", 0)

    overview = (
        arabic.get("overview")
        or english.get("overview")
        or "لا يوجد وصف متاح."
    )

    kind = "فيلم" if media_type == "movie" else "مسلسل"

    caption = (
        f"🎬 <b>{html.escape(title)}</b>\n"
        f"({html.escape(arabic_title)})\n\n"
        f"📌 النوع: {kind}\n"
        f"📅 سنة الإصدار: {html.escape(date[:4])}\n"
        f"⭐ تقييم TMDB: {rating:.1f}/10\n\n"
        f"📖 <b>القصة:</b>\n"
        f"{html.escape(overview[:650])}"
    )

    poster_path = get_arabic_poster(category, item_id)

    if poster_path:
        poster_url = (
            "https://image.tmdb.org/t/p/w500" + poster_path
        )

        telegram("sendPhoto", {
            "chat_id": chat_id,
            "photo": poster_url,
            "caption": caption[:1024],
            "parse_mode": "HTML"
        })

    else:
        send_message(chat_id, caption)


def show_top50_film(chat_id, index):
    if index < 0 or index >= len(TOP50_FILMS):
        send_message(chat_id, "الفيلم غير موجود.")
        return

    title = TOP50_FILMS[index]

    results = tmdb("search/movie", {
        "query": title,
        "language": "en-US",
        "include_adult": "false"
    }).get("results", [])

    if not results:
        send_message(
            chat_id,
            f"ما قدرت ألقى بيانات فيلم {html.escape(title)}."
        )
        return

    # اختيار أقرب نتيجة مطابقة للاسم
    match = next(
        (
            item for item in results
            if item.get("title", "").lower() == title.lower()
        ),
        results[0]
    )

    show_details(chat_id, "movie", match["id"])


def handle_message(message):
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()

    if text == "/start":
        keyboard = [
            [{"text": "🔎 بحث"}],
            [{"text": "🔥 أفضل 50 فيلم"}],
            [{"text": "🔥 أفضل 50 مسلسل"}],
            [{"text": "✨ شاهد الحصري!"}],
            [{"text": "📩 اقتراح / مشكلة"}]
        ]

        send_message(
            chat_id,
            "مرحباً 🙋🏻، انت الان داخل بوت سينما واتش",
            {"keyboard": keyboard, "resize_keyboard": True}
        )
        return

    if text == "🔎 بحث":
        send_message(
            chat_id,
            "اكتب اسم الفيلم أو المسلسل بالإنجليزي أو العربي."
        )
        return

    if text == "🔥 أفضل 50 فيلم":
        show_top50(chat_id)
        return

    if text == "🔥 أفضل 50 مسلسل":
        send_message(chat_id, "قائمة أفضل 50 مسلسل قيد التجهيز.")
        return

    if text == "✨ شاهد الحصري!":
        send_message(chat_id, "قائمة شاهد الحصري قيد التجهيز.")
        return

    if text == "📩 اقتراح / مشكلة":
        send_message(
            chat_id,
            "للتواصل مع صاحب البوت: @imshayin"
        )
        return

    if text.startswith("/"):
        return

    if not TMDB_API_KEY:
        send_message(chat_id, "مفتاح TMDB غير مضبوط.")
        return

    try:
        show_results(chat_id, text)

    except Exception as error:
        print("Search error:", error)
        send_message(chat_id, "حدث خطأ أثناء البحث. حاول مرة ثانية.")


@app.route("/", methods=["GET"])
def home():
    return "CINEMA WATCH is running"


@app.route("/webhook", methods=["POST"])
def webhook():
    if WEBHOOK_SECRET:
        received = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        )

        if received != WEBHOOK_SECRET:
            return "Unauthorized", 403

    update = request.get_json(silent=True) or {}

    if "message" in update:
        handle_message(update["message"])

    elif "callback_query" in update:
        callback = update["callback_query"]

        try:
            telegram("answerCallbackQuery", {
                "callback_query_id": callback["id"]
            })

            data = callback.get("data", "")
            chat_id = callback["message"]["chat"]["id"]

            if data.startswith("select:"):
                _, media_type, item_id = data.split(":")
                show_details(
                    chat_id, media_type, int(item_id)
                )

            elif data.startswith("top50:"):
                index = int(data.split(":")[1])
                show_top50_film(chat_id, index)

        except Exception as error:
            print("Callback error:", error)

    return "OK", 200


if BOT_TOKEN and WEBHOOK_URL:
    webhook_data = {
        "url": WEBHOOK_URL.rstrip("/") + "/webhook"
    }

    if WEBHOOK_SECRET:
        webhook_data["secret_token"] = WEBHOOK_SECRET

    try:
        telegram("setWebhook", webhook_data)
    except Exception as error:
        print("Webhook setup error:", error)

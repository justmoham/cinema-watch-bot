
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
OMDB_API_KEY = os.getenv("OMDB_API_KEY")

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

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
}

LETTERBOXD_RATINGS = {}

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

TOP50_SHOWS = [
    "Breaking Bad",
    "Planet Earth II",
    "Planet Earth",
    "Band of Brothers",
    "Chernobyl",
    "Avatar: The Last Airbender",
    "The Wire",
    "The Sopranos",
    "Blue Planet II",
    "Cosmos: A Spacetime Odyssey",
    "Cosmos",
    "Our Planet",
    "Game of Thrones",
    "Bluey",
    "The World at War",
    "Attack on Titan",
    "Fullmetal Alchemist: Brotherhood",
    "Life",
    "The Last Dance",
    "The Twilight Zone",
    "The Vietnam War",
    "Rick and Morty",
    "Better Call Saul",
    "Batman: The Animated Series",
    "Sherlock",
    "The Office",
    "Arcane",
    "The Blue Planet",
    "Clarkson's Farm",
    "Hunter x Hunter",
    "Scam 1992: The Harshad Mehta Story",
    "Frozen Planet",
    "Only Fools and Horses",
    "Human Planet",
    "The Beatles Anthology",
    "The Civil War",
    "Dexter: Resurrection",
    "Gravity Falls",
    "As If",
    "The Pitt",
    "Firefly",
    "Death Note",
    "Taskmaster",
    "Frieren: Beyond Journey's End",
    "Nathan for You",
    "The Beatles: Get Back",
    "Seinfeld",
    "Cowboy Bebop",
    "True Detective",
    "Dekalog"
]


def api_request(url, data=None, headers=None):
    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers=headers or {}
    )

    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def telegram(method, data):
    return api_request(
        f"{TELEGRAM_API}/{method}",
        data,
        {"Content-Type": "application/json"}
    )


def tmdb(path, params=None):
    params = dict(params or {})
    params["api_key"] = TMDB_API_KEY

    url = f"https://api.themoviedb.org/3/{path}?"
    url += urllib.parse.urlencode(params)

    return api_request(url)


def send_message(chat_id, text, keyboard=None):
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }

    if keyboard:
        data["reply_markup"] = keyboard

    result = telegram("sendMessage", data)
    message_id = result.get("result", {}).get("message_id")

    if message_id:
        ACTIVE_MESSAGES[chat_id] = message_id

    return result


def delete_active(chat_id):
    message_id = ACTIVE_MESSAGES.get(chat_id)

    if message_id:
        try:
            telegram("deleteMessage", {
                "chat_id": chat_id,
                "message_id": message_id
            })
        except Exception as error:
            print("Delete active message:", error)

    ACTIVE_MESSAGES.pop(chat_id, None)


def delete_message(chat_id, message_id):
    try:
        telegram("deleteMessage", {
            "chat_id": chat_id,
            "message_id": message_id
        })
    except Exception as error:
        print("Delete message:", error)


def replace_screen(chat_id, text, keyboard=None):
    delete_active(chat_id)
    return send_message(chat_id, text, keyboard)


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


def get_poster(category, item_id):
    try:
        images = tmdb(
            f"{category}/{item_id}/images",
            {"include_image_language": "ar,en,null"}
        )

        posters = images.get("posters", [])

        for language in ["ar", "en", None]:
            for poster in posters:
                if poster.get("iso_639_1") == language:
                    return poster.get("file_path")

        if posters:
            return posters[0].get("file_path")

    except Exception as error:
        print("Poster error:", error)

    return None


def get_imdb_rating(category, item_id):
    if not OMDB_API_KEY:
        return "غير مضبوط"

    try:
        external = tmdb(
            f"{category}/{item_id}/external_ids"
        )

        imdb_id = external.get("imdb_id")

        if not imdb_id:
            return "غير متوفر"

        url = "https://www.omdbapi.com/?" + urllib.parse.urlencode({
            "i": imdb_id,
            "apikey": OMDB_API_KEY
        })

        data = api_request(url)
        rating = data.get("imdbRating")

        if rating and rating != "N/A":
            return f"{rating}/10"

    except Exception as error:
        print("IMDb rating error:", error)

    return "غير متوفر"


def get_letterboxd_rating(title):
    return LETTERBOXD_RATINGS.get(
        title.lower(),
        "غير متوفر حالياً"
    )


def show_results(chat_id, query):
    LAST_SEARCH[chat_id] = query

    results = search_movies(query)

    if not results:
        replace_screen(
            chat_id,
            "ما لقيت نتائج.\nجرّب اسم ثاني.",
            {"inline_keyboard": [[{
                "text": "🔎 بحث من جديد",
                "callback_data": "search_again"
            }]]}
        )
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

    buttons.append([{
        "text": "🔙 رجوع للقائمة الرئيسية",
        "callback_data": "main_menu"
    }])

    replace_screen(
        chat_id,
        "🔎 <b>نتائج البحث</b>\n\nاختر العمل اللي تبحث عنه:",
        {"inline_keyboard": buttons}
    )


def show_top50(chat_id):
    buttons = []

    for index, title in enumerate(TOP50_FILMS):
        buttons.append([{
            "text": f"{index + 1}. {title}",
            "callback_data": f"top50:{index}"
        }])

    buttons.append([{
        "text": "🔙 القائمة الرئيسية",
        "callback_data": "main_menu"
    }])

    replace_screen(
        chat_id,
        "🔥 <b>أفضل 50 فيلم على Letterboxd</b>\n\nاختر الفيلم:",
        {"inline_keyboard": buttons}
    )


def show_top50_tv(chat_id):
    buttons = []

    for index, title in enumerate(TOP50_SHOWS):
        buttons.append([{
            "text": f"{index + 1}. {title}",
            "callback_data": f"tv50:{index}"
        }])

    buttons.append([{
        "text": "🔙 القائمة الرئيسية",
        "callback_data": "main_menu"
    }])

    replace_screen(
        chat_id,
        "🔥 <b>أفضل 50 مسلسل على IMDb</b>\n\nاختر المسلسل:",
        {"inline_keyboard": buttons}
    )


def show_details(chat_id, media_type, item_id, origin="top50"):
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

    overview = (
        arabic.get("overview")
        or english.get("overview")
        or "لا يوجد وصف متاح."
    )

    imdb_rating = get_imdb_rating(category, item_id)
    letterboxd_rating = get_letterboxd_rating(title)

    kind = "فيلم" if media_type == "movie" else "مسلسل"

    caption = (
        f"🎬 <b>{html.escape(title)}</b>\n"
        f"({html.escape(arabic_title)})\n\n"
        f"📌 النوع: {kind}\n"
        f"📅 سنة الإصدار: {html.escape(date[:4])}\n\n"
        f"⭐ <b>التقييمات</b>\n"
        f"IMDb: {html.escape(imdb_rating)}\n"
        f"Letterboxd: {html.escape(letterboxd_rating)}\n\n"
        f"📖 <b>القصة</b>\n"
        f"{html.escape(overview[:500])}"
    )

    if origin == "top50tv":
        back_button = {
            "text": "🔙 رجوع لأفضل 50 مسلسل",
            "callback_data": "back_top50tv"
        }
    elif origin == "top50":
        back_button = {
            "text": "🔙 رجوع لأفضل 50 فيلم",
            "callback_data": "back_top50"
        }
    else:
        back_button = {
            "text": "🔙 رجوع لنتائج البحث",
            "callback_data": "back_search"
        }

    keyboard = {
        "inline_keyboard": [[back_button]]
    }

    delete_active(chat_id)

    poster_path = get_poster(category, item_id)

    if poster_path:
        poster_url = (
            "https://image.tmdb.org/t/p/w500" + poster_path
        )

        result = telegram("sendPhoto", {
            "chat_id": chat_id,
            "photo": poster_url,
            "caption": caption[:1024],
            "parse_mode": "HTML",
            "reply_markup": keyboard
        })

        message_id = result.get("result", {}).get("message_id")

        if message_id:
            ACTIVE_MESSAGES[chat_id] = message_id

    else:
        send_message(chat_id, caption, keyboard)


def show_top50_film(chat_id, index):
    if index < 0 or index >= len(TOP50_FILMS):
        return

    title = TOP50_FILMS[index]

    results = tmdb("search/movie", {
        "query": title,
        "language": "en-US",
        "include_adult": "false"
    }).get("results", [])

    if not results:
        replace_screen(
            chat_id,
            f"ما قدرت ألقى بيانات فيلم {html.escape(title)}.",
            {"inline_keyboard": [[{
                "text": "🔙 رجوع لأفضل 50 فيلم",
                "callback_data": "back_top50"
            }]]}
        )
        return

    match = next(
        (
            item for item in results
            if item.get("title", "").lower() == title.lower()
        ),
        results[0]
    )

    show_details(chat_id, "movie", match["id"], "top50")


def show_top50_tv_item(chat_id, index):
    if index < 0 or index >= len(TOP50_SHOWS):
        return

    title = TOP50_SHOWS[index]

    results = tmdb("search/tv", {
        "query": title,
        "language": "en-US"
    }).get("results", [])

    if not results:
        replace_screen(
            chat_id,
            f"ما قدرت ألقى بيانات {html.escape(title)}.",
            {"inline_keyboard": [[{
                "text": "🔙 رجوع لأفضل 50 مسلسل",
                "callback_data": "back_top50tv"
            }]]}
        )
        return

    match = next(
        (
            item for item in results
            if item.get("name", "").lower() == title.lower()
        ),
        results[0]
    )

    show_details(chat_id, "tv", match["id"], "top50tv")


def show_main_menu(chat_id):
    delete_active(chat_id)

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
        {
            "keyboard": keyboard,
            "resize_keyboard": True
        }
    )


def handle_message(message):
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()

    if text == "/start":
        SEARCH_MODE[chat_id] = False
        show_main_menu(chat_id)
        return

    if text == "🔎 بحث":
        delete_active(chat_id)
        SEARCH_MODE[chat_id] = True

        send_message(
            chat_id,
            "🔎 اكتب اسم الفيلم أو المسلسل."
        )
        return

    if text == "🔥 أفضل 50 فيلم":
        SEARCH_MODE[chat_id] = False
        show_top50(chat_id)
        return

    if text == "🔥 أفضل 50 مسلسل":
        SEARCH_MODE[chat_id] = False
        show_top50_tv(chat_id)
        return

    if text == "✨ شاهد الحصري!":
        SEARCH_MODE[chat_id] = False

        replace_screen(
            chat_id,
            "قائمة شاهد الحصري قيد التجهيز."
        )
        return

    if text == "📩 اقتراح / مشكلة":
        SEARCH_MODE[chat_id] = False

        replace_screen(
            chat_id,
            "للتواصل مع صاحب البوت: @imshayin"
        )
        return

    if text.startswith("/"):
        return

    if SEARCH_MODE.get(chat_id):
        SEARCH_MODE[chat_id] = False

        delete_active(chat_id)
        delete_message(chat_id, message["message_id"])

        if not TMDB_API_KEY:
            send_message(chat_id, "مفتاح TMDB غير مضبوط.")
            return

        try:
            show_results(chat_id, text)

        except Exception as error:
            print("Search error:", error)

            replace_screen(
                chat_id,
                "حدث خطأ أثناء البحث. حاول مرة ثانية."
            )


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
                    chat_id,
                    media_type,
                    int(item_id),
                    "search"
                )

            elif data.startswith("top50:"):
                index = int(data.split(":")[1])
                show_top50_film(chat_id, index)

            elif data.startswith("tv50:"):
                index = int(data.split(":")[1])
                show_top50_tv_item(chat_id, index)

            elif data == "back_top50":
                delete_active(chat_id)
                show_top50(chat_id)

            elif data == "back_top50tv":
                delete_active(chat_id)
                show_top50_tv(chat_id)

            elif data == "back_search":
                delete_active(chat_id)

                query = LAST_SEARCH.get(chat_id)

                if query:
                    show_results(chat_id, query)
                else:
                    SEARCH_MODE[chat_id] = True
                    send_message(
                        chat_id,
                        "اكتب اسم الفيلم أو المسلسل."
                    )

            elif data == "search_again":
                delete_active(chat_id)
                SEARCH_MODE[chat_id] = True

                send_message(
                    chat_id,
                    "اكتب اسم الفيلم أو المسلسل."
                )

            elif data == "main_menu":
                show_main_menu(chat_id)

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

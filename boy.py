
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


def telegram(method, data):
    url = f"{TELEGRAM_API}/{method}"
    body = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id, text, keyboard=None):
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }

    if keyboard:
        data["reply_markup"] = {
            "keyboard": keyboard,
            "resize_keyboard": True
        }

    telegram("sendMessage", data)


def search_tmdb(query):
    params = urllib.parse.urlencode({
        "api_key": TMDB_API_KEY,
        "query": query,
        "language": "ar"
    })

    url = f"https://api.themoviedb.org/3/search/multi?{params}"

    with urllib.request.urlopen(url, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    results = []

    for item in data.get("results", []):
        if item.get("media_type") in ["movie", "tv"]:
            results.append(item)

    return results[:5]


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
            keyboard
        )
        return

    if text == "🔎 بحث":
        send_message(chat_id, "اكتب اسم الفيلم أو المسلسل اللي تبغى تبحث عنه.")
        return

    if text == "🔥 أفضل 50 فيلم":
        send_message(chat_id, "قائمة أفضل 50 فيلم قيد التجهيز.")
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
            "لإرسال اقتراح أو مشكلة، تواصل مع صاحب البوت: @imshayin"
        )
        return

    if text.startswith("/"):
        return

    if not TMDB_API_KEY:
        send_message(chat_id, "مفتاح قاعدة البيانات غير مضبوط حالياً.")
        return

    try:
        results = search_tmdb(text)

        if not results:
            send_message(chat_id, "ما لقيت نتائج. جرّب تكتب الاسم بالإنجليزي.")
            return

        for item in results:
            media_type = item.get("media_type")
            title = item.get("title") or item.get("name") or "بدون عنوان"
            date = item.get("release_date") or item.get("first_air_date") or "غير معروف"
            rating = item.get("vote_average", 0)
            overview = item.get("overview") or "لا يوجد وصف متاح."

            kind = "فيلم" if media_type == "movie" else "مسلسل"

            result_text = (
                f"🎬 <b>{html.escape(title)}</b>\n"
                f"النوع: {kind}\n"
                f"سنة الإصدار: {html.escape(date[:4])}\n"
                f"التقييم: ⭐ {rating:.1f}/10\n\n"
                f"{html.escape(overview[:500])}"
            )

            poster = item.get("poster_path")

            if poster:
                result_text += (
                    "\n\n🖼️ "
                    f"https://image.tmdb.org/t/p/w500{poster}"
                )

            send_message(chat_id, result_text)

    except Exception:
        send_message(
            chat_id,
            "صار خطأ أثناء البحث. جرّب مرة ثانية بعد قليل."
        )


@app.route("/", methods=["GET"])
def home():
    return "CINEMA WATCH is running"


@app.route("/webhook", methods=["POST"])
def webhook():
    if WEBHOOK_SECRET:
        received_secret = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        )
        if received_secret != WEBHOOK_SECRET:
            return "Unauthorized", 403

    update = request.get_json(silent=True) or {}
    message = update.get("message")

    if message and message.get("text"):
        handle_message(message)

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

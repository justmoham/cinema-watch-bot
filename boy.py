
import os
import json
import urllib.request
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

API = f"https://api.telegram.org/bot{TOKEN}/"

keyboard = {
    "keyboard": [
        ["🔎 بحث"],
        ["🔥 أفضل 50 فيلم", "🔥 أفضل 50 مسلسل"],
        ["✨ شاهد الحصري!"],
        ["📩 اقتراح / مشكلة"]
    ],
    "resize_keyboard": True
}

def telegram(method, data):
    req = urllib.request.Request(
        API + method,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read())

def send(chat_id, text, markup=None):
    data = {"chat_id": chat_id, "text": text}
    if markup:
        data["reply_markup"] = markup
    telegram("sendMessage", data)

@app.route("/")
def home():
    return "CINEMA WATCH BOT IS RUNNING"

@app.route("/webhook", methods=["POST"])
def webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        return "Unauthorized", 403

    update = request.get_json(silent=True) or {}
    message = update.get("message", {})
    text = message.get("text", "")
    chat = message.get("chat", {})
    chat_id = chat.get("id")

    if not chat_id or not text:
        return {"ok": True}

    if text == "/start":
        send(
            chat_id,
            "مرحباً 🙋🏻، انت الان داخل بوت سينما واتش",
            keyboard
        )

    elif text == "🔎 بحث":
        send(chat_id, "اكتب اسم الفيلم أو المسلسل اللي تبحث عنه.")

    elif text == "🔥 أفضل 50 فيلم":
        send(chat_id, "قائمة أفضل 50 فيلم قيد التجهيز.")

    elif text == "🔥 أفضل 50 مسلسل":
        send(chat_id, "قائمة أفضل 50 مسلسل قيد التجهيز.")

    elif text == "✨ شاهد الحصري!":
        send(chat_id, "قائمة أحدث الأفلام قيد التجهيز.")

    elif text == "📩 اقتراح / مشكلة":
        send(chat_id, "تواصل مع صاحب البوت:\n@imshayin")

    else:
        send(chat_id, "اختر خدمة من القائمة الرئيسية.")

    return {"ok": True}

if TOKEN and WEBHOOK_URL and WEBHOOK_SECRET:
    telegram("setWebhook", {
        "url": WEBHOOK_URL.rstrip("/") + "/webhook",
        "secret_token": WEBHOOK_SECRET
    })

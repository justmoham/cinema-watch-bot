
import os
import json
import time
import urllib.request
import urllib.parse

TOKEN = os.environ["BOT_TOKEN"]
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

def send(chat_id, text, markup=None):
    data = {"chat_id": chat_id, "text": text}
    if markup:
        data["reply_markup"] = markup

    request = urllib.request.Request(
        API + "sendMessage",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(request, timeout=20)

def main():
    offset = None

    while True:
        try:
            params = {"timeout": 30}
            if offset is not None:
                params["offset"] = offset

            url = API + "getUpdates?" + urllib.parse.urlencode(params)
            updates = json.loads(
                urllib.request.urlopen(url, timeout=40).read()
            )

            for update in updates.get("result", []):
                offset = update["update_id"] + 1
                message = update.get("message")

                if not message or "text" not in message:
                    continue

                chat_id = message["chat"]["id"]
                text = message["text"]

                if text == "/start":
                    send(
                        chat_id,
                        "مرحباً 🙋🏻، انت الان داخل بوت سينما واتش 🎬",
                        keyboard
                    )

                elif text == "🔎 بحث":
                    send(chat_id, "اكتب اسم الفيلم أو المسلسل اللي تبحث عنه.")

                elif text == "🔥 أفضل 50 فيلم":
                    send(chat_id, "قائمة أفضل 50 فيلم بنجهزها لك قريباً.")

                elif text == "🔥 أفضل 50 مسلسل":
                    send(chat_id, "قائمة أفضل 50 مسلسل بنجهزها لك قريباً.")

                elif text == "✨ شاهد الحصري!":
                    send(chat_id, "قائمة أحدث الأفلام بنجهزها لك قريباً.")

                elif text == "📩 اقتراح / مشكلة":
                    send(
                        chat_id,
                        "للتواصل مع صاحب البوت:\n@imshayin"
                    )

                else:
                    send(chat_id, "اختر خدمة من القائمة الرئيسية.")

        except Exception as error:
            print("Error:", error)
            time.sleep(5)

if __name__ == "__main__":
    main()

import os
import time
import requests

RUBIKA_TOKEN = os.getenv("RUBIKA_TOKEN")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHANNEL = "@irankhabar8l8"

RUBIKA_API = "https://botapi.rubika.ir/v3"

offset_id = None

def rubika_request(method, data=None):
    url = f"{RUBIKA_API}/{RUBIKA_TOKEN}/{method}"
    response = requests.post(url, json=data or {}, timeout=30)
    response.raise_for_status()
    return response.json()

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    response = requests.post(
        url,
        json={
            "chat_id": TELEGRAM_CHANNEL,
            "text": text
        },
        timeout=30
    )
    response.raise_for_status()
    result = response.json()

    if not result.get("ok"):
        raise Exception(result)

def main():
    global offset_id

    if not RUBIKA_TOKEN or not TELEGRAM_TOKEN:
        raise Exception("توکن‌ها تنظیم نشده‌اند!")

    print("ربات انتقال پیام روشن شد!")

    while True:
        try:
            data = {"limit": 20}

            if offset_id:
                data["offset_id"] = offset_id

            result = rubika_request("getUpdates", data)

            for update in result.get("updates", []):
                offset_id = update.get("update_id", offset_id)

                message = update.get("new_message", {})
                text = message.get("text", "")

                if text and text != "/start":
                    send_to_telegram(
                        text + "\n\nمنبع: روبیکا"
                    )
                    print("پیام ارسال شد.")

        except Exception as error:
            print("خطا:", error)

        time.sleep(5)

if __name__ == "__main__":
    main()

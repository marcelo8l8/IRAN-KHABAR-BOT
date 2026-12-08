
import os
import asyncio
import requests

from rubika_bot_api.api import Robot

RUBIKA_TOKEN = os.getenv("RUBIKA_TOKEN")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

TELEGRAM_CHANNEL = "@irankhabar8l8"

if not RUBIKA_TOKEN or not TELEGRAM_TOKEN:
    raise RuntimeError("توکن‌ها تنظیم نشده‌اند!")

bot = Robot(token=RUBIKA_TOKEN)


def send_telegram(text):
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
        raise RuntimeError(str(result))


@bot.on_message()
async def forward_message(bot_instance, message):
    text = (message.text or "").strip()

    if not text or text.startswith("/"):
        return

    # جایگزینی لینک کانال اصلی با لینک کانال خودت
    text = text.replace("@PersiaLine", "@irankhabar8l8")

    try:
        send_telegram(text)

        await message.reply("✅ پیام به تلگرام ارسال شد.")

        print("پیام ارسال شد.")

    except Exception as error:
        print("خطا:", error)
        await message.reply("❌ ارسال ناموفق بود.")


if __name__ == "__main__":
    print("IRAN KHABAR BOT روشن شد!")
    asyncio.run(bot.run())
    

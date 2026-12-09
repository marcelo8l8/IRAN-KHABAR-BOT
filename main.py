
import os
import json
import time
import requests
from bs4 import BeautifulSoup
from rubika_bot_api.api import Robot

TOKEN = os.getenv("RUBIKA_TOKEN")
DEST = os.getenv("RUBIKA_CHAT_ID")

CHANNELS = ["NE_WG", "khabarehir"]
STATE_FILE = "state.json"

if not TOKEN or not DEST:
    raise RuntimeError("تنظیمات روبیکا ناقص است")

bot = Robot(token=TOKEN)

try:
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        state = json.load(f)
except:
    state = {}

def get_posts(channel):
    url = f"https://t.me/s/{channel}"
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=25
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    posts = []

    for item in soup.select(".tgme_widget_message_wrap"):
        msg = item.select_one(".tgme_widget_message")
        if not msg:
            continue

        post_id = msg.get("data-post", "").split("/")[-1]
        if not post_id.isdigit():
            continue

        text_el = item.select_one(".tgme_widget_message_text")
        text = text_el.get_text("\n", strip=True) if text_el else ""

        posts.append((int(post_id), text))

    return sorted(posts)

for channel in CHANNELS:
    try:
        posts = get_posts(channel)

        if not posts:
            continue

        last_id = int(state.get(channel, 0))

        # بار اول فقط آخرین شناسه ذخیره می‌شود
        if last_id == 0:
            state[channel] = posts[-1][0]
            print(f"{channel}: آماده دریافت پست‌های جدید")
            continue

        for post_id, text in posts:
            if post_id <= last_id:
                continue

            if text:
                message = (
                    f"{text}\n\n"
                    f"منبع: https://t.me/{channel}/{post_id}"
                )
                result = bot.send_message_sync(
                    chat_id=DEST,
                    text=message
                )
                print(f"ارسال {channel}/{post_id}: {result}")
                time.sleep(1)

            state[channel] = post_id

    except Exception as e:
        print(f"خطا در {channel}: {e}")

with open(STATE_FILE, "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=2)

print("بررسی کانال‌ها تمام شد.")

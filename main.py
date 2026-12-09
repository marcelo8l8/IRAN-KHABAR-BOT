
import os
import re
import json
import time
import requests
from html import unescape
from rubika_bot_api.api import Robot

RUBIKA_TOKEN = os.getenv("RUBIKA_TOKEN")
RUBIKA_CHAT_ID = os.getenv("RUBIKA_CHAT_ID")

CHANNELS = ["NE_WG", "khabarehir"]
SEEN_FILE = "seen.json"

if not RUBIKA_TOKEN or not RUBIKA_CHAT_ID:
    raise RuntimeError("تنظیمات روبیکا ناقص است!")

bot = Robot(token=RUBIKA_TOKEN)
session = requests.Session()

def load_seen():
    try:
        with open(SEEN_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_seen(data):
    with open(SEEN_FILE, "w") as f:
        json.dump(data, f)

def get_posts(channel):
    url = f"https://t.me/s/{channel}"
    response = session.get(url, timeout=30)
    response.raise_for_status()

    html = response.text
    pattern = r'data-post="([^"]+)"'
    ids = re.findall(pattern, html)

    posts = []
    for post_id in dict.fromkeys(ids):
        block = html.split(f'data-post="{post_id}"', 1)[-1]
        block = block.split('js-widget_message', 1)[0]

        match = re.search(
            r'tgme_widget_message_text[^>]*>(.*?)</div>',
            block,
            re.S
        )

        if match:
            text = re.sub(r'<br\s*/?>', '\n', match.group(1))
            text = re.sub(r'<[^>]+>', '', text)
            text = unescape(text).strip()

            if text:
                posts.append((post_id, text))

    return posts

def send_to_rubika(text):
    result = bot.send_message_sync(
        chat_id=RUBIKA_CHAT_ID,
        text=text[:4000]
    )
    print("ارسال:", result)

def main():
    seen = load_seen()

    for channel in CHANNELS:
        try:
            posts = get_posts(channel)

            if channel not in seen:
                seen[channel] = [
                    item[0] for item in posts
                ]
                continue

            old_ids = set(seen[channel])

            for post_id, text in reversed(posts):
                if post_id in old_ids:
                    continue

                link = f"https://t.me/{post_id}"
                message = (
                    f"{text}\n\n"
                    f"منبع: https://t.me/{post_id}"
                )

                send_to_rubika(message)
                seen[channel].append(post_id)

            seen[channel] = seen[channel][-200:]

        except Exception as error:
            print("خطا در", channel, error)

    save_seen(seen)

if __name__ == "__main__":
    print("IRAN KHABAR FORWARDER STARTED")
    while True:
        main()
        time.sleep(60)
        

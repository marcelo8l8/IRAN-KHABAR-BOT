import os
import json
import time
import requests
from bs4 import BeautifulSoup
from rubika_bot_api.api import Robot

TOKEN = os.getenv("RUBIKA_TOKEN")
DESTINATION = os.getenv("RUBIKA_CHAT_ID")

CHANNELS = ["NE_WG", "khabarehir"]
STATE_FILE = "state.json"

if not TOKEN or not DESTINATION:
    raise RuntimeError("تنظیمات روبیکا ناقص است")

bot = Robot(token=TOKEN)

def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)

def get_posts(channel, before=None):
    url = f"https://t.me/s/{channel}"
    params = {"before": before} if before else {}

    response = requests.get(
        url,
        params=params,
        timeout=25,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    posts = []

    for item in soup.select(".tgme_widget_message_wrap"):
        element = item.select_one("[data-post]")
        if not element:
            continue

        post_id = element.get("data-post", "").split("/")[-1]

        try:
            post_id = int(post_id)
        except:
            continue

        text_element = item.select_one(".tgme_widget_message_text")
        if not text_element:
            text_element = item.select_one(".tgme_widget_message_caption")

        if not text_element:
            continue

        text = text_element.get_text("\n", strip=True)

        if text:
            posts.append({
                "id": post_id,
                "text": text,
                "channel": channel
            })

    return posts

def send_post(post):
    message = (
        post["text"]
        + "\n\nمنبع: https://t.me/"
        + post["channel"]
        + "/"
        + str(post["id"])
    )

    result = bot.send_message_sync(
        chat_id=DESTINATION,
        text=message
    )

    print("ارسال شد:", post["channel"], post["id"])
    print(result)

def main():
    state = load_state()

    for channel in CHANNELS:
        print("بررسی کانال:", channel)

        last_id = int(state.get(channel, 0))
        posts = get_posts(channel)

        if not posts:
            print("خبری پیدا نشد")
            continue

        newest_id = max(p["id"] for p in posts)

        if last_id == 0:
            state[channel] = newest_id
            save_state(state)
            print("شناسه اولیه ثبت شد")
            continue

        all_posts = list(posts)
        oldest_id = min(p["id"] for p in posts)

        for _ in range(4):
            if oldest_id <= last_id:
                break

            older = get_posts(channel, before=oldest_id)
            if not older:
                break

            all_posts.extend(older)
            oldest_id = min(p["id"] for p in older)

        new_posts = [
            p for p in all_posts if p["id"] > last_id
        ]

        new_posts.sort(key=lambda p: p["id"])

        for post in new_posts:
            send_post(post)
            time.sleep(2)

        if new_posts:
            state[channel] = max(p["id"] for p in new_posts)
            save_state(state)

    print("بررسی تمام شد")

if __name__ == "__main__":
    main()


import os
import json
import re
import requests
import subprocess
from bs4 import BeautifulSoup

TOKEN = os.getenv("RUBIKA_TOKEN")
DESTINATION = os.getenv("RUBIKA_CHAT_ID")

MY_CHANNEL = "@akhbariran8l8"
CHANNELS = ["NE_WG", "khabarehir"]
STATE_FILE = "state.json"

if not TOKEN or not DESTINATION:
    raise RuntimeError("تنظیمات روبیکا ناقص است")


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)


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

        try:
            post_id = int(element.get("data-post").split("/")[-1])
        except (ValueError, AttributeError):
            continue

        text_element = (
            item.select_one(".tgme_widget_message_text")
            or item.select_one(".tgme_widget_message_caption")
        )

        if text_element:
            text = text_element.get_text("\n", strip=True)

            if text:
                posts.append({
                    "id": post_id,
                    "text": text,
                    "channel": channel
                })

    return posts


def clean_text(text):
    # حذف آیدی کانال‌های مبدأ
    text = re.sub(
        r"(?i)(?<!\w)@(khabarehir|NE_WG)\b",
        "",
        text
    )

    # مرتب‌سازی فاصله‌ها
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def send_post(post):
    cleaned = clean_text(post["text"])

    if not cleaned:
        return

    message = cleaned + "\n\n" + MY_CHANNEL

    url = f"https://botapi.rubika.ir/v3/{TOKEN}/sendMessage"

    response = requests.post(
        url,
        json={
            "chat_id": DESTINATION,
            "text": message
        },
        timeout=30
    )

    response.raise_for_status()
    result = response.json()

    if result.get("status") not in (None, "OK"):
        raise RuntimeError(f"خطای روبیکا: {result}")

    print("ارسال شد:", post["channel"], post["id"])


def save_github_state():
    if os.getenv("GITHUB_ACTIONS") != "true":
        return

    try:
        subprocess.run(
            ["git", "config", "user.name", "github-actions[bot]"],
            check=True
        )

        subprocess.run(
            ["git", "config", "user.email",
             "41898282+github-actions[bot]@users.noreply.github.com"],
            check=True
        )

        subprocess.run(["git", "add", STATE_FILE], check=True)

        changed = subprocess.run(
            ["git", "diff", "--cached", "--quiet"]
        ).returncode

        if changed != 0:
            subprocess.run(
                ["git", "commit", "-m", "Save bot state"],
                check=True
            )
            subprocess.run(["git", "push"], check=True)
            print("وضعیت ذخیره شد")

    except Exception as error:
        print("هشدار ذخیره وضعیت:", error)


def main():
    state = load_state()

    for channel in CHANNELS:
        print("بررسی کانال:", channel)

        last_id = int(state.get(channel, 0))
        posts = get_posts(channel)

        if not posts:
            print("پستی پیدا نشد")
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
            state[channel] = post["id"]
            save_state(state)

    save_github_state()
    print("بررسی تمام شد")


if __name__ == "__main__":
    main()
    

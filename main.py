

import os
import json
import re
import time
import requests
from bs4 import BeautifulSoup

TOKEN = os.getenv("RUBIKA_TOKEN")
DESTINATION = os.getenv("RUBIKA_CHAT_ID")

MY_CHANNEL = "@akhbariran8l8"
CHANNELS = ["NE_WG", "khabarehir"]
STATE_FILE = "state.json"

CHECK_INTERVAL = 30
MAX_RUNTIME_SECONDS = 340 * 60

if not TOKEN or not DESTINATION:
    raise RuntimeError("تنظیمات روبیکا ناقص است")

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)


def get_posts(channel):
    url = f"https://t.me/s/{channel}"
    response = session.get(url, timeout=25)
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
    # حذف آیدی کانال‌های منبع
    text = re.sub(
        r"(?i)(?<!\w)@[A-Za-z0-9_]+",
        lambda m: (
            m.group(0)
            if m.group(0).lower() == MY_CHANNEL.lower()
            else ""
        ),
        text
    )

    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def detect_category(text):
    lower_text = text.lower()

    if any(word in lower_text for word in [
        "خبر فوری", "فوری", "لحظاتی پیش", "همین الان"
    ]):
        return "🚨 خبر فوری"

    if any(word in lower_text for word in [
        "موشک", "انفجار", "حمله", "جنگ", "تنگه هرمز"
    ]):
        return "🔴 خبر مهم"

    if any(word in lower_text for word in [
        "اقتصاد", "قیمت", "بازار", "دلار", "طلا"
    ]):
        return "💰 اخبار اقتصادی"

    if any(word in lower_text for word in [
        "فوتبال", "ورزش", "تیم", "مسابقه"
    ]):
        return "⚽ اخبار ورزشی"

    if any(word in lower_text for word in [
        "هواشناسی", "بارندگی", "دما", "آب و هوا"
    ]):
        return "🌤 اخبار هواشناسی"

    return "📰 آخرین اخبار"


def send_post(post):
    cleaned = clean_text(post["text"])

    if not cleaned:
        return False

    category = detect_category(cleaned)

    # قالب اختصاصی کانال اخبار ایران
    message = (
        "🇮🇷 اخبار ایران\n"
        "━━━━━━━━━━━━━━\n\n"
        f"{category}\n\n"
        f"{cleaned}\n\n"
        "━━━━━━━━━━━━━━\n"
        f"☑️ اخبار ایران\n"
        f"{MY_CHANNEL}\n\n"
        "📢 برای دریافت آخرین اخبار عضو کانال شوید."
    )

    url = f"https://botapi.rubika.ir/v3/{TOKEN}/sendMessage"

    response = session.post(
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
    return True


def check_channels(state):
    for channel in CHANNELS:
        try:
            print("بررسی کانال:", channel)
            posts = get_posts(channel)

            if not posts:
                continue

            last_id = int(state.get(channel, 0))

            if last_id == 0:
                state[channel] = max(p["id"] for p in posts)
                save_state(state)
                print("شناسه اولیه ثبت شد:", channel)
                continue

            new_posts = [
                p for p in posts
                if p["id"] > last_id
            ]

            new_posts.sort(key=lambda p: p["id"])

            for post in new_posts:
                if send_post(post):
                    state[channel] = post["id"]
                    save_state(state)

        except Exception as error:
            print("خطا در", channel, ":", error)


def main():
    state = load_state()
    started = time.monotonic()

    print("ربات رضا روشن شد!")
    print("قالب حرفه‌ای اخبار فعال شد.")
    print("بررسی خودکار هر ۳۰ ثانیه فعال است.")

    while time.monotonic() - started < MAX_RUNTIME_SECONDS:
        check_channels(state)

        remaining = MAX_RUNTIME_SECONDS - (
            time.monotonic() - started
        )

        if remaining <= 0:
            break

        print("بررسی تمام شد؛ ۳۰ ثانیه استراحت...")
        time.sleep(min(CHECK_INTERVAL, remaining))

    save_state(state)
    print("زمان این اجرا تمام شد.")


if __name__ == "__main__":
    main()
        

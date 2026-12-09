
import os
import json
import time
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TOKEN = os.getenv("RUBIKA_TOKEN")
DESTINATION = os.getenv("RUBIKA_CHAT_ID")

MY_CHANNEL = "@akhbariran8l8"
CHANNELS = ["NE_WG", "khabarehir"]
STATE_FILE = "state.json"

if not TOKEN or not DESTINATION:
    raise RuntimeError("تنظیمات روبیکا ناقص است")

session = requests.Session()

retry = Retry(
    total=3,
    connect=3,
    read=3,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "POST"]
)

session.mount("https://", HTTPAdapter(max_retries=retry))

session.headers.update({
    "User-Agent": "Mozilla/5.0"
})


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    temp_file = STATE_FILE + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

    os.replace(temp_file, STATE_FILE)


def get_posts(channel, before=None):
    url = f"https://t.me/s/{channel}"

    params = {}
    if before:
        params["before"] = before

    response = session.get(
        url,
        params=params,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    posts = []

    for item in soup.select(".tgme_widget_message_wrap"):
        element = item.select_one("[data-post]")

        if not element:
            continue

        try:
            post_id = int(
                element.get("data-post").split("/")[-1]
            )
        except (ValueError, AttributeError):
            continue

        text_element = (
            item.select_one(".tgme_widget_message_text")
            or item.select_one(".tgme_widget_message_caption")
        )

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
    message = post["text"] + "\n\n" + MY_CHANNEL

    url = (
        f"https://botapi.rubika.ir/v3/"
        f"{TOKEN}/sendMessage"
    )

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

    print(
        "ارسال موفق:",
        post["channel"],
        post["id"]
    )


def process_channel(channel, state):
    print("\nبررسی کانال:", channel)

    last_id = int(state.get(channel, 0))

    posts = get_posts(channel)

    if not posts:
        print("پست متنی پیدا نشد")
        return

    all_posts = list(posts)
    oldest_id = min(p["id"] for p in posts)

    # دریافت پست های قدیمی تر در صورت وجود فاصله
    for _ in range(10):
        if last_id == 0 or oldest_id <= last_id:
            break

        older = get_posts(channel, before=oldest_id)

        if not older:
            break

        all_posts.extend(older)
        oldest_id = min(p["id"] for p in older)

        time.sleep(1)

    newest_id = max(p["id"] for p in all_posts)

    # اولین اجرا فقط شناسه آخرین پست را ثبت می کند
    if last_id == 0:
        state[channel] = newest_id
        save_state(state)
        print("شناسه اولیه ثبت شد:", newest_id)
        return

    new_posts = [
        p for p in all_posts
        if p["id"] > last_id
    ]

    new_posts.sort(key=lambda p: p["id"])

    if not new_posts:
        print("پیام جدیدی وجود ندارد")
        return

    for post in new_posts:
        # فقط پس از ارسال موفق شناسه ذخیره می شود
        send_post(post)

        state[channel] = post["id"]
        save_state(state)

        time.sleep(1)

    print("تعداد پیام های ارسال شده:", len(new_posts))


def main():
    state = load_state()

    for channel in CHANNELS:
        try:
            process_channel(channel, state)

        except Exception as error:
            print(
                "خطا در کانال",
                channel,
                ":",
                repr(error)
            )

    print("\nبررسی تمام شد")


if __name__ == "__main__":
    main()
    

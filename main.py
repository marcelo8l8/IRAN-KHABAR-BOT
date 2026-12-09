

import os
import json
import re
import time
import io
import requests
import arabic_reshaper

from bidi.algorithm import get_display
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont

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

API = f"https://botapi.rubika.ir/v3/{TOKEN}"


def fa(text):
    return get_display(arabic_reshaper.reshape(str(text)))


def get_font(size):
    fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "Vazir-Regular.ttf"
    ]

    for path in fonts:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)

    raise RuntimeError("فونت فارسی پیدا نشد")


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
    lower = text.lower()

    if any(w in lower for w in [
        "خبر فوری", "فوری", "لحظاتی پیش"
    ]):
        return "🚨 خبر فوری"

    if any(w in lower for w in [
        "موشک", "انفجار", "حمله", "جنگ", "تنگه هرمز"
    ]):
        return "🌍 گزارش منطقه‌ای"

    if any(w in lower for w in [
        "اقتصاد", "قیمت", "بازار", "دلار", "طلا"
    ]):
        return "💰 اخبار اقتصادی"

    if any(w in lower for w in [
        "فوتبال", "ورزش", "تیم", "مسابقه"
    ]):
        return "⚽ اخبار ورزشی"

    if any(w in lower for w in [
        "هواشناسی", "بارندگی", "دما"
    ]):
        return "🌤 اخبار هواشناسی"

    return "📰 آخرین اخبار"


def get_headline(text):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return "آخرین اخبار"

    headline = lines[0]

    if len(headline) < 12 and len(lines) > 1:
        headline += " - " + lines[1]

    if len(headline) > 100:
        headline = headline[:97] + "..."

    return headline


def create_news_image(text, category):
    width, height = 1200, 675

    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)

    # پس‌زمینه گرادیانی
    for y in range(height):
        ratio = y / height

        r = int(10 + ratio * 8)
        g = int(20 + ratio * 8)
        b = int(42 + ratio * 18)

        draw.line(
            (0, y, width, y),
            fill=(r, g, b)
        )

    # نوار قرمز بالای تصویر
    draw.rectangle(
        (0, 0, width, 15),
        fill=(220, 35, 50)
    )

    # کادرهای تزئینی
    draw.rounded_rectangle(
        (45, 45, 1155, 630),
        radius=30,
        outline=(75, 95, 125),
        width=3
    )

    draw.rounded_rectangle(
        (820, 85, 1110, 155),
        radius=20,
        fill=(190, 35, 48)
    )

    font_brand = get_font(34)
    font_category = get_font(30)
    font_title = get_font(55)
    font_footer = get_font(27)

    # نام رسانه
    draw.text(
        (1080, 220),
        fa("🇮🇷 اخبار ایران"),
        font=font_brand,
        fill=(255, 255, 255),
        anchor="ra"
    )

    # دسته‌بندی
    draw.text(
        (1080, 130),
        fa(category),
        font=font_category,
        fill=(255, 255, 255),
        anchor="ra"
    )

    # تیتر خبر
    headline = get_headline(text)

    lines = [
        headline[i:i + 24]
        for i in range(0, len(headline), 24)
    ]

    y = 310

    for line in lines[:3]:
        draw.text(
            (1080, y),
            fa(line),
            font=font_title,
            fill=(255, 255, 255),
            anchor="ra"
        )
        y += 85

    # خط جداکننده
    draw.line(
        (100, 535, 1100, 535),
        fill=(220, 35, 50),
        width=5
    )

    # امضای کانال
    draw.text(
        (1080, 575),
        fa("@akhbariran8l8"),
        font=font_footer,
        fill=(220, 220, 230),
        anchor="ra"
    )

    output = io.BytesIO()
    image.save(output, format="JPEG", quality=92)
    output.seek(0)

    return output


def rubika_request(method, data):
    response = session.post(
        f"{API}/{method}",
        json=data,
        timeout=40
    )

    response.raise_for_status()
    result = response.json()

    if result.get("status") != "OK":
        raise RuntimeError(f"خطای روبیکا: {result}")

    return result


def send_image(image_data, caption):
    # مرحله اول: درخواست آدرس آپلود
    result = rubika_request(
        "requestSendFile",
        {"type": "Image"}
    )

    upload_url = result.get("data", {}).get("upload_url")

    if not upload_url:
        raise RuntimeError("آدرس آپلود تصویر دریافت نشد")

    # مرحله دوم: آپلود تصویر
    image_data.seek(0)

    upload_response = session.post(
        upload_url,
        files={
            "file": (
                "news.jpg",
                image_data,
                "image/jpeg"
            )
        },
        timeout=60
    )

    upload_response.raise_for_status()
    upload_result = upload_response.json()

    file_id = (
        upload_result.get("data", {}).get("file_id")
        or upload_result.get("file_id")
    )

    if not file_id:
        raise RuntimeError(
            f"شناسه فایل دریافت نشد: {upload_result}"
        )

    # مرحله سوم: ارسال تصویر به کانال
    rubika_request(
        "sendFile",
        {
            "chat_id": DESTINATION,
            "file_id": file_id,
            "text": caption
        }
    )


def send_text(caption):
    rubika_request(
        "sendMessage",
        {
            "chat_id": DESTINATION,
            "text": caption
        }
    )


def send_post(post):
    cleaned = clean_text(post["text"])

    if not cleaned:
        return False

    category = detect_category(cleaned)

    caption = (
        f"🇮🇷 اخبار ایران\n"
        f"━━━━━━━━━━━━━━\n\n"
        f"{category}\n\n"
        f"{cleaned}\n\n"
        f"━━━━━━━━━━━━━━\n"
        f"☑️ اخبار ایران\n"
        f"{MY_CHANNEL}\n\n"
        f"📢 برای دریافت آخرین اخبار عضو کانال شوید."
    )

    try:
        image_data = create_news_image(
            cleaned,
            category
        )

        send_image(image_data, caption)

        print("خبر تصویری ارسال شد:", post["id"])

    except Exception as error:
        print("خطای ارسال تصویر؛ ارسال متن:", error)

        send_text(caption)

        print("خبر متنی ارسال شد:", post["id"])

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
                state[channel] = max(
                    p["id"] for p in posts
                )

                save_state(state)

                print("شناسه اولیه ثبت شد:", channel)
                continue

            new_posts = [
                p for p in posts
                if p["id"] > last_id
            ]

            new_posts.sort(
                key=lambda p: p["id"]
            )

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
    print("ارسال خبر تصویری فعال شد.")

    while time.monotonic() - started < MAX_RUNTIME_SECONDS:
        check_channels(state)

        remaining = (
            MAX_RUNTIME_SECONDS
            - (time.monotonic() - started)
        )

        if remaining <= 0:
            break

        print("۳۰ ثانیه استراحت...")
        time.sleep(
            min(CHECK_INTERVAL, remaining)
        )

    save_state(state)

    print("زمان این اجرا تمام شد.")


if __name__ == "__main__":
    main()
    

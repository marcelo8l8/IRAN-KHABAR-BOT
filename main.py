
import os
import asyncio
import json
from rubika_bot_api.api import Robot

TOKEN = os.getenv("RUBIKA_TOKEN")

if not TOKEN:
    raise RuntimeError("RUBIKA_TOKEN تنظیم نشده است!")

bot = Robot(token=TOKEN)

@bot.on_message()
async def debug_message(bot_instance, message):
    print("\n========== NEW MESSAGE ==========")

    for field in [
        "chat_id",
        "chat_type",
        "sender_id",
        "message_id",
        "text",
        "type"
    ]:
        print(f"{field}: {getattr(message, field, 'ندارد')}")

    raw = getattr(message, "__dict__", {})
    print("RAW DATA:")
    print(json.dumps(raw, ensure_ascii=False, default=str))

    print("=================================")

if __name__ == "__main__":
    print("DEBUG BOT STARTED")
    asyncio.run(bot.run())
    


import os
import asyncio
from rubika_bot_api.api import Robot

token = os.getenv("RUBIKA_TOKEN")

if not token:
    raise RuntimeError("RUBIKA_TOKEN پیدا نشد")

bot = Robot(token=token)

print("BOT STARTED - WAITING FOR MESSAGES", flush=True)

@bot.on_message()
async def receive_message(bot_instance, message):
    print("NEW MESSAGE RECEIVED!", flush=True)
    print("CHAT ID:", getattr(message, "chat_id", None), flush=True)
    print("SENDER:", getattr(message, "sender_id", None), flush=True)
    print("TEXT:", getattr(message, "text", None), flush=True)
    print("MESSAGE DATA:", getattr(message, "__dict__", {}), flush=True)

if __name__ == "__main__":
    asyncio.run(bot.run())
    

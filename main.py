
import os
import re
import json
import time
import requests
from html import unescape
from rubika_bot_api.api import Robot

import os
import asyncio
from rubika_bot_api.api import Robot

bot = Robot(token=os.getenv("RUBIKA_TOKEN"))

@bot.on_message()
async def debug(bot, message):
    print("CHAT_ID:", message.chat_id)
    print("CHAT_TYPE:", message.chat_type)

if __name__ == "__main__":
    asyncio.run(bot.run())
    

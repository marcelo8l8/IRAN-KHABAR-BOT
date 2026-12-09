
import os
import requests
import json

TOKEN = os.getenv("RUBIKA_TOKEN")

if not TOKEN:
    raise RuntimeError("RUBIKA_TOKEN تنظیم نشده!")

url = f"https://botapi.rubika.ir/v3/{TOKEN}/getUpdates"

try:
    response = requests.post(
        url,
        json={"limit": 100},
        timeout=30
    )

    print("HTTP:", response.status_code, flush=True)

    data = response.json()
    print(json.dumps(data, ensure_ascii=False, indent=2), flush=True)

except Exception as e:
    print("ERROR:", str(e), flush=True)
    

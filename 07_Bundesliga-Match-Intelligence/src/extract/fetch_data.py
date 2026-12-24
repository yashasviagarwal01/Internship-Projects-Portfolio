
import requests
import json
import time
from pathlib import Path

BASE_URL = "https://api.openligadb.de"

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

leagues = ["bl1", "bl2"]
seasons = range(2010, 2026)

for league in leagues:
    for season in seasons:

        filename = RAW_DIR / f"{league}_{season}.json"

        if filename.exists():
            print(f"Already downloaded: {league} {season}")
            continue

        url = f"{BASE_URL}/getmatchdata/{league}/{season}"

        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()

            with open(filename, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)

            print(f"Downloaded: {league} {season} | Matches: {len(data)}")

        except Exception as error:
            print(f"Failed: {league} {season} | Error: {error}")

        time.sleep(1)

print("\nData extraction completed!")

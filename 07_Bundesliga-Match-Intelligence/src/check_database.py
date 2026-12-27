
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"

files = list(DATA_DIR.glob("*.json"))

print("Total JSON files:", len(files))

total_matches = 0

for file in files:
    with open(file, "r", encoding="utf-8") as f:
        matches = json.load(f)
        total_matches += len(matches)

print("Total match records:", total_matches)

print("\nJSON files found:")

for file in files:
    print("-", file.name)

print("\nData check completed successfully!")

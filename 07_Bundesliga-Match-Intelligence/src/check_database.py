
from sqlalchemy import text
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from db_connection import engine

files = list(Path("data/raw").glob("*.json"))

print("Total JSON files:", len(files))

total_matches = 0

for file in files:
    with open(file, "r", encoding="utf-8") as f:
        matches = json.load(f)
        total_matches += len(matches)

print("Total match records:", total_matches)

query = text("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'public'
    ORDER BY table_name;
""")

with engine.connect() as connection:
    tables = connection.execute(query).fetchall()

print("\nPostgreSQL Tables:")

for table in tables:
    print("-", table[0])

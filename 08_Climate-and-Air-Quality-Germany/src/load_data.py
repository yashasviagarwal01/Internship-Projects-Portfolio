
import json
import pyodbc
from pathlib import Path
from datetime import datetime

# Project folders
BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"

# SQL Server connection
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=YASHASVI;"
    "DATABASE=Climate_Germany;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

cursor = conn.cursor()

# Get city IDs
city_rows = cursor.execute(
    "SELECT city_id, city_name FROM dim_city"
).fetchall()

city_ids = {name: city_id for city_id, name in city_rows}

weather_count = 0
air_count = 0

print("Starting data loading...")


# ==================================
# 1. LOAD WEATHER DATA
# ==================================

for file in sorted(RAW.glob("weather_*.json")):

    parts = file.stem.split("_")
    city = parts[1]
    city_id = city_ids.get(city)

    if city_id is None:
        print("City not found:", city)
        continue

    data = json.loads(file.read_text(encoding="utf-8"))
    daily = data["daily"]

    for i, date in enumerate(daily["time"]):

        # Insert date first
        cursor.execute("""
            IF NOT EXISTS (
                SELECT 1 FROM dim_date WHERE date_key = ?
            )
            INSERT INTO dim_date
            VALUES (
                ?, YEAR(?), MONTH(?), DATEPART(DAYOFYEAR, ?),
                CASE
                    WHEN MONTH(?) IN (12,1,2) THEN 'Winter'
                    WHEN MONTH(?) IN (3,4,5) THEN 'Spring'
                    WHEN MONTH(?) IN (6,7,8) THEN 'Summer'
                    ELSE 'Autumn'
                END
            )
        """, date, date, date, date, date, date, date, date)

        # Insert weather record
        cursor.execute("""
            IF NOT EXISTS (
                SELECT 1 FROM fact_weather_daily
                WHERE city_id = ? AND date_key = ?
            )
            INSERT INTO fact_weather_daily
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        city_id, date,
        city_id, date,
        daily["temperature_2m_max"][i],
        daily["temperature_2m_min"][i],
        daily["temperature_2m_mean"][i],
        daily["precipitation_sum"][i],
        daily["wind_speed_10m_max"][i],
        round(daily["sunshine_duration"][i] / 3600, 2)
        )

        weather_count += 1

    conn.commit()
    print("Weather loaded:", city, file.stem[-4:])


# ==================================
# 2. LOAD AIR QUALITY DATA
# ==================================

for file in sorted(RAW.glob("air_*.json")):

    parts = file.stem.split("_")
    city = parts[1]
    city_id = city_ids.get(city)

    if city_id is None:
        print("City not found:", city)
        continue

    data = json.loads(file.read_text(encoding="utf-8"))
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    for i, timestamp in enumerate(times):

        # Convert timestamp string to Python datetime
        ts = datetime.fromisoformat(timestamp)

        def get_value(key):
            values = hourly.get(key, [])
            if i < len(values):
                return values[i]
            return None

        cursor.execute("""
            IF NOT EXISTS (
                SELECT 1 FROM fact_air_hourly
                WHERE city_id = ? AND ts_utc = ?
            )
            INSERT INTO fact_air_hourly
            VALUES (?, ?, ?, ?, ?, ?)
        """,
        city_id, ts,
        city_id, ts,
        get_value("pm10"),
        get_value("pm2_5"),
        get_value("nitrogen_dioxide"),
        get_value("ozone")
        )

        air_count += 1

    conn.commit()
    print("Air quality loaded:", city, file.stem[-4:])


# ==================================
# 3. FINISH
# ==================================

conn.close()

print("\n================================")
print("DATA LOADING COMPLETED!")
print("Weather records:", weather_count)
print("Air quality records:", air_count)
print("================================")

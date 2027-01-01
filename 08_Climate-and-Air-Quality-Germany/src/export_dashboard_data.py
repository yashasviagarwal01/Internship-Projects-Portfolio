
import pandas as pd
import pyodbc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "processed"
OUTPUT.mkdir(parents=True, exist_ok=True)

print("Connecting to SQL Server...")

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=YASHASVI;"
    "DATABASE=Climate_Germany;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

print("Loading weather data...")

weather_query = """
SELECT
    c.city_name,
    c.state_name,
    w.date_key,
    w.temp_max_c,
    w.temp_min_c,
    w.temp_mean_c,
    w.precipitation_mm,
    w.wind_max_kmh,
    w.sunshine_hours
FROM fact_weather_daily w
INNER JOIN dim_city c
    ON w.city_id = c.city_id
ORDER BY w.date_key
"""

weather = pd.read_sql_query(weather_query, conn)
weather["date_key"] = pd.to_datetime(weather["date_key"])
weather.to_csv(OUTPUT / "weather_daily.csv", index=False)

print("Weather exported:", len(weather))

print("Loading hourly air quality data...")

air_query = """
SELECT
    c.city_name,
    a.ts_utc,
    a.pm10_ugm3,
    a.pm25_ugm3,
    a.no2_ugm3,
    a.o3_ugm3
FROM fact_air_hourly a
INNER JOIN dim_city c
    ON a.city_id = c.city_id
ORDER BY c.city_name, a.ts_utc
"""

hourly = pd.read_sql_query(air_query, conn)
conn.close()

hourly["ts_utc"] = pd.to_datetime(hourly["ts_utc"])
hourly["date_key"] = hourly["ts_utc"].dt.normalize()
hourly = hourly.sort_values(["city_name", "ts_utc"])

hourly["o3_8h"] = (
    hourly.groupby("city_name")["o3_ugm3"]
    .transform(lambda x: x.rolling(8, min_periods=8).mean())
)

air_daily = (
    hourly.groupby(["city_name", "date_key"], as_index=False)
    .agg(
        pm10_mean=("pm10_ugm3", "mean"),
        pm25_mean=("pm25_ugm3", "mean"),
        no2_mean=("no2_ugm3", "mean"),
        o3_max8h=("o3_8h", "max"),
        hours_present=("ts_utc", "count")
    )
)

air_daily.to_csv(OUTPUT / "air_daily.csv", index=False)

print("Air quality exported:", len(air_daily))
print("EXPORT COMPLETED!")
print("Files saved in:", OUTPUT)

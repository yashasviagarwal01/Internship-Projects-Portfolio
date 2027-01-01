
import requests
import json
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CITIES = {
    "Berlin": (52.5200, 13.4050),
    "Hamburg": (53.5511, 9.9937),
    "Munich": (48.1351, 11.5820),
    "Dusseldorf": (51.2277, 6.7735),
    "Stuttgart": (48.7758, 9.1829),
    "Dresden": (51.0504, 13.7373),
    "Hannover": (52.3759, 9.7320),
    "Mainz": (49.9929, 8.2473),
    "Wiesbaden": (50.0782, 8.2398),
    "Saarbrucken": (49.2402, 6.9969),
    "Kiel": (54.3233, 10.1228),
    "Schwerin": (53.6355, 11.4012),
    "Potsdam": (52.3906, 13.0645),
    "Magdeburg": (52.1205, 11.6276),
    "Erfurt": (50.9848, 11.0299),
    "Bremen": (53.0793, 8.8017)
}

def download_data(url, params):
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=120)

            if response.status_code == 429:
                print("Rate limit reached. Waiting...")
                time.sleep(10)
                continue

            response.raise_for_status()
            return response.json()

        except Exception as error:
            print("Request failed:", error)
            time.sleep(5)

    return None


def collect_weather(city, lat, lon, year):
    url = "https://archive-api.open-meteo.com/v1/archive"

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "temperature_2m_mean,precipitation_sum,"
            "wind_speed_10m_max,sunshine_duration"
        ),
        "timezone": "UTC"
    }

    data = download_data(url, params)

    if data:
        path = RAW_DIR / f"weather_{city}_{year}.json"
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file)

        print("Weather saved:", city, year)


def collect_air(city, lat, lon, year):
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"

    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"

    if year == 2022:
        start_date = "2022-08-01"

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "pm10,pm2_5,nitrogen_dioxide,ozone",
        "timezone": "UTC"
    }

    data = download_data(url, params)

    if data:
        path = RAW_DIR / f"air_{city}_{year}.json"
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file)

        print("Air quality saved:", city, year)


if __name__ == "__main__":

    for city, (lat, lon) in CITIES.items():

        for year in range(2015, 2026):
            collect_weather(city, lat, lon, year)
            time.sleep(1)

        for year in range(2022, 2026):
            collect_air(city, lat, lon, year)
            time.sleep(1)

    print("\nDATA COLLECTION COMPLETED!")

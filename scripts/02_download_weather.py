"""
Step 2: Download hourly weather for the 5 LA airports from the Open-Meteo archive API.

Why it is done this way:
- One request per airport per quarter (5 airports x 12 quarters = 60 requests). Open-Meteo
  counts a request longer than 2 weeks as several "weighted" calls, so the full pull is
  roughly 400 weighted calls, far below the free limit of 10,000 per day.
- timezone=America/Los_Angeles makes the API return LOCAL times, which is the same clock
  BTS uses for departure times. That lets us join flights to weather with a simple
  equality on (airport, hour).
- Each raw JSON response is saved to disk, so the cleaning step never needs to call the
  API again.
- NOTE: this is reanalysis model data (ERA5 / ECMWF), not readings from an airport
  weather station. We state that as a limitation in the report.
"""
import csv
import json
import os
import time
import requests

HERE = os.path.dirname(__file__)
AIRPORTS_CSV = os.path.join(HERE, "..", "data", "raw", "ref", "airports.csv")
OUT_DIR = os.path.join(HERE, "..", "data", "raw", "weather")
API_URL = "https://archive-api.open-meteo.com/v1/archive"
LA_AIRPORTS = ["LAX", "BUR", "LGB", "SNA", "ONT"]
HOURLY_VARS = "temperature_2m,precipitation,rain,weather_code,cloud_cover,wind_speed_10m,wind_gusts_10m,relative_humidity_2m"

# Start and end date of each quarter
QUARTERS = [
    ("01-01", "03-31"),
    ("04-01", "06-30"),
    ("07-01", "09-30"),
    ("10-01", "12-31"),
]


def read_airport_coordinates():
    # Look up each LA airport's latitude/longitude in the OurAirports file.
    coords = {}
    with open(AIRPORTS_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            code = row["iata_code"]
            if code in LA_AIRPORTS and row["iso_country"] == "US":
                coords[code] = (row["latitude_deg"], row["longitude_deg"])
    return coords


def fetch(airport, lat, lon, start_date, end_date, out_path):
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": HOURLY_VARS,
        "timezone": "America/Los_Angeles",
        "wind_speed_unit": "kmh",
    }
    for attempt in range(1, 6):
        try:
            response = requests.get(API_URL, params=params, timeout=60)
            if response.status_code == 429:
                # 429 = rate limited. Wait a minute and try again.
                print("  rate limited, waiting 60s")
                time.sleep(60)
                continue
            response.raise_for_status()
            data = response.json()
            with open(out_path, "w") as f:
                json.dump(data, f)
            hours = len(data["hourly"]["time"])
            print(f"{airport} {start_date}..{end_date}: {hours} hours")
            return True
        except Exception as error:
            print(f"{airport} {start_date}: failed ({error}), retrying")
            time.sleep(5 * attempt)
    return False


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    coords = read_airport_coordinates()
    print("Airport coordinates:", coords)

    for airport in LA_AIRPORTS:
        lat, lon = coords[airport]
        for year in [2023, 2024, 2025]:
            quarter_number = 1
            for start_md, end_md in QUARTERS:
                out_path = os.path.join(OUT_DIR, f"{airport}_{year}_Q{quarter_number}.json")
                if not os.path.exists(out_path):
                    fetch(airport, lat, lon, f"{year}-{start_md}", f"{year}-{end_md}", out_path)
                    # A short pause keeps us far below the per-minute limit
                    time.sleep(1)
                quarter_number = quarter_number + 1


if __name__ == "__main__":
    main()

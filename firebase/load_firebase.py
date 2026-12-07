"""
Load a read-focused subset of the database into Firebase Realtime Database (REST API).

Two JSON trees:
  /daily_summary/{airport}/{YYYY-MM-DD}
        departures, on_time_pct, cancelled, avg_dep_delay, total_precip_mm, max_gust_kmh
        -> 5 airports x 1,096 days = 5,480 nodes.
        Firebase has no GROUP BY, so these totals are computed ONCE here (in MySQL)
        and stored ready-made.
  /flights/{YYYY-MM-DD}/{flight_key}
        every flight touching an LA airport in ONE sample month (Feb 2024, which had
        major LA storms). The carrier name, delay causes and departure-hour weather are
        copied INTO each flight record (denormalized), because Firebase cannot join.

Why PUT and PATCH:
  - PUT replaces whatever is at a path (used for each airport's whole summary tree).
  - PATCH merges children into a path without deleting siblings (used per day of
    flights, so re-running a single day never wipes the other days).

Usage:  python firebase/load_firebase.py
"""
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import config  # noqa: E402

BASE = config.FIREBASE_URL.rstrip("/")
SAMPLE_START = "2024-02-01"
SAMPLE_END = "2024-02-29"


def to_number(value):
    # MySQL returns DECIMAL values as Decimal objects, which JSON cannot store
    if value is None:
        return None
    if isinstance(value, int):
        return value
    return round(float(value), 2)


def load_daily_summary(cursor):
    # One row per (LA airport, day). Weather totals come from a separate aggregate
    # of weather_hour, joined on airport + date.
    cursor.execute("""
        SELECT f.origin_code, f.flight_date,
               COUNT(*) AS departures,
               ROUND(100 * AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay_min < 15 END), 1) AS on_time_pct,
               SUM(f.cancelled) AS cancelled,
               ROUND(AVG(f.dep_delay_min), 1) AS avg_dep_delay,
               w.total_precip_mm, w.max_gust_kmh
        FROM flight f
        JOIN (SELECT airport_code, DATE(obs_time) AS day,
                     SUM(precip_mm) AS total_precip_mm, MAX(wind_gust_kmh) AS max_gust_kmh
              FROM weather_hour
              GROUP BY airport_code, DATE(obs_time)) w
          ON w.airport_code = f.origin_code AND w.day = f.flight_date
        WHERE f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
        GROUP BY f.origin_code, f.flight_date, w.total_precip_mm, w.max_gust_kmh
        ORDER BY f.origin_code, f.flight_date""")
    trees = {}
    count = 0
    for row in cursor.fetchall():
        airport = row[0]
        day = row[1].strftime("%Y-%m-%d")   # YYYY-MM-DD keys sort correctly as strings
        if airport not in trees:
            trees[airport] = {}
        trees[airport][day] = {
            "departures": row[2],
            "on_time_pct": to_number(row[3]),
            "cancelled": to_number(row[4]),
            "avg_dep_delay": to_number(row[5]),
            "total_precip_mm": to_number(row[6]),
            "max_gust_kmh": to_number(row[7]),
        }
        count = count + 1

    for airport in trees:
        start = time.time()
        response = requests.put(f"{BASE}/daily_summary/{airport}.json", data=json.dumps(trees[airport]), timeout=120)
        response.raise_for_status()
        print(f"  PUT /daily_summary/{airport}: {len(trees[airport])} days in {time.time() - start:.1f}s")
    print(f"daily_summary: {count} nodes")
    return count


def load_sample_flights(cursor):
    cursor.execute("""
        SELECT f.flight_date, f.carrier_code, c.carrier_name, f.flight_number, f.tail_number,
               f.origin_code, f.dest_code, f.sched_dep, f.sched_arr,
               f.dep_delay_min, f.arr_delay_min, f.cancelled, cr.description, f.diverted,
               dc.carrier_min, dc.weather_min, dc.nas_min, dc.security_min, dc.late_aircraft_min,
               w.temperature_c, w.precip_mm, w.wind_gust_kmh, w.weather_code
        FROM flight f
        JOIN carrier c ON c.carrier_code = f.carrier_code
        LEFT JOIN cancellation_reason cr ON cr.code = f.cancellation_code
        LEFT JOIN delay_cause dc ON dc.flight_id = f.flight_id
        LEFT JOIN weather_hour w
               ON w.airport_code = f.origin_code
              AND w.obs_time = f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE
        WHERE f.flight_date BETWEEN %s AND %s""", (SAMPLE_START, SAMPLE_END))

    by_date = {}
    count = 0
    for row in cursor.fetchall():
        day = row[0].strftime("%Y-%m-%d")
        # Key: carrier + flight number + origin, e.g. "WN1234_BUR" (unique within a day)
        flight_key = f"{row[1]}{row[3]}_{row[5]}"
        record = {
            "carrier_code": row[1],
            "carrier_name": row[2],          # copied in (denormalized)
            "flight_number": row[3],
            "tail_number": row[4],
            "origin": row[5],
            "dest": row[6],
            "sched_dep": row[7].strftime("%Y-%m-%d %H:%M"),
            "sched_arr": row[8].strftime("%Y-%m-%d %H:%M"),
            "dep_delay_min": row[9],
            "arr_delay_min": row[10],
            "cancelled": bool(row[11]),
            "cancellation_reason": row[12],
            "diverted": bool(row[13]),
        }
        if row[14] is not None:
            record["delay_causes"] = {
                "carrier": row[14], "weather": row[15], "nas": row[16],
                "security": row[17], "late_aircraft": row[18],
            }
        if row[19] is not None:
            record["departure_weather"] = {
                "temperature_c": to_number(row[19]), "precip_mm": to_number(row[20]),
                "wind_gust_kmh": to_number(row[21]), "weather_code": row[22],
            }
        # Firebase drops null children anyway; leaving them out keeps the JSON small
        clean_record = {}
        for field in record:
            if record[field] is not None:
                clean_record[field] = record[field]
        if day not in by_date:
            by_date[day] = {}
        by_date[day][flight_key] = clean_record
        count = count + 1

    for day in sorted(by_date):
        response = requests.patch(f"{BASE}/flights/{day}.json", data=json.dumps(by_date[day]), timeout=120)
        response.raise_for_status()
        print(f"  PATCH /flights/{day}: {len(by_date[day])} flights")
    print(f"flights: {count} records for {SAMPLE_START}..{SAMPLE_END}")
    return count


def main():
    conn = config.connect()
    cursor = conn.cursor()
    load_daily_summary(cursor)
    load_sample_flights(cursor)
    conn.close()


if __name__ == "__main__":
    main()

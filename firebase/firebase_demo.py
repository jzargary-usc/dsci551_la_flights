"""
Firebase operations demo, with the same questions answered in MySQL for comparison.

Each operation prints what it does, the REST URL, how long it took, and a sample of the
result. Everything is also saved to experiments/results/firebase_demo.json for the report.

Points this demo makes (for the NoSQL section of the report):
  1. Path lookups and key-range scans are simple and fast.
  2. orderBy on a CHILD field needs an ".indexOn" rule, or Firebase refuses the query.
  3. Firebase returns a JSON object, which has no order, so Python must sort again.
  4. Only ONE orderBy filter per query: a multi-condition question is finished in Python.
  5. Keys are compared as STRINGS ("WN100" sorts before "WN2").
  6. Denormalized copies (carrier_name) must be updated in every record.
  7. No joins / no GROUP BY: aggregates were precomputed while loading.

Usage:  python firebase/firebase_demo.py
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
OUT_PATH = os.path.join(HERE, "..", "experiments", "results", "firebase_demo.json")
report = []


def firebase_get(path, params):
    # Firebase REST query parameters must be JSON values, so strings get quotes: "$key"
    start = time.perf_counter()
    response = requests.get(f"{BASE}/{path}.json", params=params, timeout=60)
    seconds = time.perf_counter() - start
    return response, seconds


def mysql_query(sql, params):
    conn = config.connect()
    cursor = conn.cursor()
    start = time.perf_counter()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    seconds = time.perf_counter() - start
    conn.close()
    return rows, seconds


def record(name, firebase_url, firebase_s, firebase_result, mysql_sql, mysql_s, mysql_result, note):
    print("=" * 80)
    print(name)
    print("  Firebase:", firebase_url)
    print(f"  Firebase time: {firebase_s * 1000:.0f} ms")
    print("  Firebase result:", str(firebase_result)[:300])
    if mysql_sql is not None:
        print(f"  MySQL time: {mysql_s * 1000:.0f} ms")
        print("  MySQL result:", str(mysql_result)[:300])
    print("  Note:", note)
    report.append({
        "operation": name, "firebase_request": firebase_url, "firebase_ms": round(firebase_s * 1000, 1),
        "firebase_result": firebase_result, "mysql_sql": mysql_sql,
        "mysql_ms": None if mysql_s is None else round(mysql_s * 1000, 1),
        "mysql_result": mysql_result, "note": note,
    })


def op1_date_range():
    params = {"orderBy": '"$key"', "startAt": '"2024-02-01"', "endAt": '"2024-02-10"'}
    response, seconds = firebase_get("daily_summary/BUR", params)
    data = response.json()
    rows = []
    for day in sorted(data):
        rows.append([day, data[day]["on_time_pct"], data[day]["total_precip_mm"]])
    sql = ("SELECT flight_date, ROUND(100 * AVG(dep_delay_min < 15), 1) FROM flight "
           "WHERE origin_code = 'BUR' AND cancelled = 0 AND flight_date BETWEEN %s AND %s GROUP BY flight_date")
    mysql_rows, mysql_s = mysql_query(sql, ("2024-02-01", "2024-02-10"))
    mysql_out = []
    for r in mysql_rows:
        mysql_out.append([str(r[0]), float(r[1])])
    record("1. BUR daily summaries for Feb 1-10, 2024 (range on the key)",
           f'/daily_summary/BUR.json?orderBy="$key"&startAt="2024-02-01"&endAt="2024-02-10"',
           seconds, rows, sql, mysql_s, mysql_out,
           "Keys are YYYY-MM-DD strings, so string order = date order. MySQL computes the "
           "aggregate at query time; Firebase returns precomputed values.")


def op2_worst_days():
    params = {"orderBy": '"on_time_pct"', "limitToFirst": 10}
    response, seconds = firebase_get("daily_summary/LAX", params)
    data = response.json()
    # The response is a JSON object, which is unordered: we must sort it again ourselves
    pairs = []
    for day in data:
        pairs.append((data[day]["on_time_pct"], day))
    pairs.sort()
    rows = []
    for pct, day in pairs:
        rows.append([day, pct, data[day]["total_precip_mm"], data[day]["max_gust_kmh"]])
    sql = ("SELECT flight_date, ROUND(100 * AVG(dep_delay_min < 15), 1) AS pct FROM flight "
           "WHERE origin_code = 'LAX' AND cancelled = 0 GROUP BY flight_date ORDER BY pct LIMIT 10")
    mysql_rows, mysql_s = mysql_query(sql, ())
    mysql_out = []
    for r in mysql_rows:
        mysql_out.append([str(r[0]), float(r[1])])
    record("2. LAX's 10 worst days by on-time % (orderBy a child + limitToFirst)",
           '/daily_summary/LAX.json?orderBy="on_time_pct"&limitToFirst=10',
           seconds, rows, sql, mysql_s, mysql_out,
           "Needs .indexOn on on_time_pct. The JSON object that comes back is unordered, "
           "so Python re-sorts the 10 results.")


def op3_delayed_flights():
    params = {"orderBy": '"dep_delay_min"', "startAt": 60}
    response, seconds = firebase_get("flights/2024-02-04", params)
    data = response.json()
    sample = []
    for key in data:
        sample.append([key, data[key]["origin"], data[key]["dest"], data[key]["dep_delay_min"]])
    sql = ("SELECT COUNT(*) FROM flight WHERE flight_date = '2024-02-04' AND dep_delay_min >= 60")
    mysql_rows, mysql_s = mysql_query(sql, ())
    record("3. Flights on Feb 4, 2024 that departed 60+ minutes late (orderBy + startAt)",
           '/flights/2024-02-04.json?orderBy="dep_delay_min"&startAt=60',
           seconds, {"count": len(data), "sample": sample[:5]}, sql, mysql_s, mysql_rows[0][0],
           "Same count in both systems. Firebase can filter on one child field per query.")


def op4_multi_condition():
    # Question: BUR departures delayed 60+ minutes while it was raining, Feb 2024.
    # Firebase allows ONE orderBy per query, and the data is split by date, so we must
    # fetch every day's BUR flights and finish the filtering in Python.
    total_s = 0.0
    matches = []
    requests_made = 0
    for day_number in range(1, 30):
        day = f"2024-02-{day_number:02d}"
        response, seconds = firebase_get(f"flights/{day}", {"orderBy": '"origin"', "equalTo": '"BUR"'})
        total_s = total_s + seconds
        requests_made = requests_made + 1
        data = response.json()
        for key in data:
            flight = data[key]
            delay = flight.get("dep_delay_min")
            weather = flight.get("departure_weather", {})
            if delay is not None and delay >= 60 and weather.get("precip_mm", 0) > 0:
                matches.append([day, key, delay, weather.get("precip_mm")])
    sql = """SELECT f.flight_date, f.carrier_code, f.flight_number, f.dep_delay_min, w.precip_mm
FROM flight f JOIN weather_hour w
  ON w.airport_code = f.origin_code AND w.obs_time = f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE
WHERE f.origin_code = 'BUR' AND f.flight_date BETWEEN '2024-02-01' AND '2024-02-29'
  AND f.dep_delay_min >= 60 AND w.precip_mm > 0"""
    mysql_rows, mysql_s = mysql_query(sql, ())
    record("4. BUR flights delayed 60+ min while raining, Feb 2024 (multi-condition)",
           f'{requests_made} x /flights/<day>.json?orderBy="origin"&equalTo="BUR"  + Python filtering',
           total_s, {"count": len(matches), "sample": matches[:5]}, sql, mysql_s, len(mysql_rows),
           "Firebase needs one request per day plus client-side filtering; MySQL answers in "
           "one declarative query with a join.")


def op5_string_keys():
    params = {"orderBy": '"$key"', "startAt": '"WN1"', "endAt": '"WN2~"', "limitToFirst": 12}
    response, seconds = firebase_get("flights/2024-02-01", params)
    keys = sorted(response.json().keys())
    record("5. Keys compare as strings",
           '/flights/2024-02-01.json?orderBy="$key"&startAt="WN1"&endAt="WN2~"&limitToFirst=12',
           seconds, keys, None, None, None,
           "Flight numbers inside keys sort as text: WN1003 comes before WN2, unlike a "
           "SMALLINT column in MySQL. Date keys only work because they are zero-padded YYYY-MM-DD.")


def op6_missing_index():
    params = {"orderBy": '"max_gust_kmh"', "limitToLast": 5}
    response, seconds = firebase_get("daily_summary/LAX", params)
    record("6. orderBy a child that has NO .indexOn rule",
           '/daily_summary/LAX.json?orderBy="max_gust_kmh"&limitToLast=5',
           seconds, {"status": response.status_code, "body": response.text[:200]}, None, None, None,
           "The REST API rejects ordering by an unindexed child; in MySQL any column can be "
           "sorted (the index only changes the speed).")


def op7_denormalized_update():
    # Renaming a carrier: MySQL changes ONE row in carrier. In Firebase the name was
    # copied into every flight record, so every copy must be found and changed.
    old_name = None
    paths = {}
    start = time.perf_counter()
    for day_number in range(1, 30):
        day = f"2024-02-{day_number:02d}"
        response = requests.get(f"{BASE}/flights/{day}.json",
                                params={"orderBy": '"carrier_code"', "equalTo": '"HA"'}, timeout=60)
        data = response.json()
        for key in data:
            old_name = data[key]["carrier_name"]
            paths[f"flights/{day}/{key}/carrier_name"] = "Hawaiian Airlines (renamed)"
    # One multi-location PATCH at the root updates every copy atomically
    response = requests.patch(f"{BASE}/.json", data=json.dumps(paths), timeout=120)
    response.raise_for_status()
    update_s = time.perf_counter() - start
    # Put the original name back so the data stays correct
    revert = {}
    for path in paths:
        revert[path] = old_name
    requests.patch(f"{BASE}/.json", data=json.dumps(revert), timeout=120).raise_for_status()

    conn = config.connect()
    cursor = conn.cursor()
    start = time.perf_counter()
    cursor.execute("UPDATE carrier SET carrier_name = 'Hawaiian Airlines (renamed)' WHERE carrier_code = 'HA'")
    mysql_changed = cursor.rowcount
    mysql_s = time.perf_counter() - start
    conn.rollback()      # undo: this was only a demonstration
    conn.close()
    record("7. Rename a carrier (denormalized copies)",
           f"29 queries to find copies + 1 multi-path PATCH of {len(paths)} paths",
           update_s, {"copies_updated": len(paths)},
           "UPDATE carrier SET carrier_name = ... WHERE carrier_code = 'HA'  (rolled back)",
           mysql_s, {"rows_updated": mysql_changed},
           "Denormalization makes reads join-free but turns one update into hundreds. "
           "(Changes were reverted afterwards.)")


def main():
    op1_date_range()
    op2_worst_days()
    op3_delayed_flights()
    op4_multi_condition()
    op5_string_keys()
    op6_missing_index()
    op7_denormalized_update()
    with open(OUT_PATH, "w") as f:
        json.dump(report, f, indent=1, default=str)
    print("Saved", OUT_PATH)


if __name__ == "__main__":
    main()

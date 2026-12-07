"""
The query workload (Q1 - Q11). This file is the single source of truth for the SQL:
the Streamlit app, the experiment runner, and sql/queries.sql all use these strings.

Each query has:
  - question: the real-world question in plain English
  - sql:      the SQL, with named parameters written as %(name)s
  - params:   default values for those parameters

Definitions used throughout:
  - "On time" follows the BTS/FAA rule: less than 15 minutes late.
  - Weather is matched on (airport, scheduled hour). The scheduled hour is the
    scheduled time with its minutes removed: sched_dep - INTERVAL MINUTE(sched_dep) MINUTE.
    The generated column sched_dep_hour stores the same value. A join that starts from
    weather_hour must name that column to use its full index (experiment E8).

Run this file directly to regenerate sql/queries.sql:
    python scripts/queries.py
"""
import os

LA_LIST = "('LAX','BUR','LGB','SNA','ONT')"

QUERIES = {}

QUERIES["Q1"] = {
    "title": "On-time departure rate by airport and month",
    "question": "Which LA airport has the best on-time departure rate each month, and how does it change by season?",
    "sql": f"""
SELECT f.origin_code AS airport,
       CONCAT(YEAR(f.flight_date), '-', LPAD(MONTH(f.flight_date), 2, '0')) AS month,
       CASE
           WHEN MONTH(f.flight_date) IN (12, 1, 2) THEN 'Winter'
           WHEN MONTH(f.flight_date) IN (3, 4, 5)  THEN 'Spring'
           WHEN MONTH(f.flight_date) IN (6, 7, 8)  THEN 'Summer'
           ELSE 'Fall'
       END AS season,
       COUNT(*) AS departures,
       ROUND(100 * AVG(f.dep_delay_min < 15), 1) AS on_time_pct
FROM flight f
WHERE f.origin_code IN {LA_LIST}
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
  AND f.cancelled = 0
  AND (%(carrier)s = 'ALL' OR f.carrier_code = %(carrier)s)
GROUP BY f.origin_code, month, season
ORDER BY f.origin_code, month""",
    "params": {"carrier": "ALL", "start_date": "2023-01-01", "end_date": "2025-12-31"},
}

QUERIES["Q2"] = {
    "title": "Most reliable airline on a route",
    "question": "On a given route (for example BUR -> LAS or LAX -> SFO), which airline is most reliable?",
    # arr_delay_min IS NULL exactly when a flight was cancelled or diverted, so
    # filtering on it (instead of on cancelled/diverted) lets the covering index
    # (origin_code, dest_code, carrier_code, arr_delay_min) answer the whole query.
    "sql": """
SELECT c.carrier_name,
       COUNT(*) AS flights,
       ROUND(AVG(f.arr_delay_min), 1) AS avg_arr_delay_min,
       ROUND(100 * AVG(f.arr_delay_min < 15), 1) AS on_time_arrival_pct
FROM flight f
JOIN carrier c ON c.carrier_code = f.carrier_code
WHERE f.origin_code = %(origin)s
  AND f.dest_code = %(dest)s
  AND f.arr_delay_min IS NOT NULL
GROUP BY c.carrier_name
HAVING COUNT(*) >= 30
ORDER BY on_time_arrival_pct DESC""",
    "params": {"origin": "LAX", "dest": "SFO"},
}

QUERIES["Q3"] = {
    "title": "Departure delay by hour of day",
    "question": "At each airport, which hour of the day has the worst average departure delay?",
    "sql": f"""
WITH hourly AS (
    SELECT f.origin_code AS airport,
           HOUR(f.sched_dep) AS dep_hour,
           COUNT(*) AS departures,
           AVG(f.dep_delay_min) AS avg_dep_delay
    FROM flight f
    WHERE f.origin_code IN {LA_LIST}
      AND f.cancelled = 0
      AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
      AND (%(carrier)s = 'ALL' OR f.carrier_code = %(carrier)s)
    GROUP BY f.origin_code, HOUR(f.sched_dep)
    HAVING COUNT(*) >= 100
)
SELECT airport, dep_hour, departures,
       ROUND(avg_dep_delay, 1) AS avg_dep_delay_min,
       RANK() OVER (PARTITION BY airport ORDER BY avg_dep_delay DESC) AS rank_worst
FROM hourly
ORDER BY airport, dep_hour""",
    "params": {"carrier": "ALL", "start_date": "2023-01-01", "end_date": "2025-12-31"},
}

QUERIES["Q4"] = {
    "title": "20 most-delayed flights at an airport",
    "question": "What were the 20 most-delayed flights (by arrival delay) departing a chosen airport during a chosen period?",
    "sql": """
SELECT f.flight_date, f.carrier_code, f.flight_number, f.origin_code, f.dest_code,
       f.sched_dep, f.dep_delay_min, f.arr_delay_min
FROM flight f
WHERE f.origin_code = %(airport)s
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
  AND (%(carrier)s = 'ALL' OR f.carrier_code = %(carrier)s)
ORDER BY f.arr_delay_min DESC
LIMIT 20""",
    "params": {"carrier": "ALL", "airport": "LGB", "start_date": "2024-01-01", "end_date": "2024-12-31"},
}

QUERIES["Q5"] = {
    "title": "Delays and cancellations in rain or gusty wind",
    "question": "When it is raining or gusty at departure time, how much do delays and cancellations rise compared with dry, calm hours?",
    "sql": """
SELECT CASE
           WHEN w.precip_mm > 0 THEN '1. Rain'
           WHEN w.wind_gust_kmh >= 40 THEN '2. Dry but gusty (40+ km/h)'
           ELSE '3. Dry and calm'
       END AS weather_condition,
       COUNT(*) AS departures,
       ROUND(AVG(f.dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100 * AVG(f.dep_delay_min >= 15), 1) AS delayed_15_pct,
       ROUND(100 * AVG(f.cancelled), 2) AS cancelled_pct
FROM flight f
JOIN weather_hour w
  ON w.airport_code = f.origin_code
 AND w.obs_time = f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE
WHERE f.flight_date BETWEEN %(start_date)s AND %(end_date)s
  AND (%(carrier)s = 'ALL' OR f.carrier_code = %(carrier)s)
GROUP BY weather_condition
ORDER BY weather_condition""",
    "params": {"carrier": "ALL", "start_date": "2023-01-01", "end_date": "2025-12-31"},
}

QUERIES["Q6"] = {
    "title": "Reported weather delays vs. actual weather",
    "question": "How often do airlines report a weather delay at an LA airport when the weather data shows no rain and light wind?",
    # Note for interpretation: a BTS "weather delay" can be caused by weather anywhere
    # on the route (destination, en route), not just at the LA departure airport.
    "sql": f"""
SELECT f.origin_code AS airport,
       COUNT(*) AS weather_delayed_flights,
       SUM(w.precip_mm = 0 AND w.wind_gust_kmh < 30) AS benign_weather_at_departure,
       ROUND(100 * AVG(w.precip_mm = 0 AND w.wind_gust_kmh < 30), 1) AS benign_pct,
       ROUND(AVG(d.weather_min), 1) AS avg_weather_delay_min
FROM delay_cause d
JOIN flight f ON f.flight_id = d.flight_id
JOIN weather_hour w
  ON w.airport_code = f.origin_code
 AND w.obs_time = f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE
WHERE d.weather_min > 0
  AND f.origin_code IN {LA_LIST}
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
GROUP BY f.origin_code
ORDER BY benign_pct DESC""",
    "params": {"start_date": "2023-01-01", "end_date": "2025-12-31"},
}

QUERIES["Q7"] = {
    "title": "Leading cancellation causes by airport and year",
    "question": "What are the leading causes of cancellation at each LA airport, by year?",
    "sql": f"""
SELECT f.origin_code AS airport,
       YEAR(f.flight_date) AS year,
       cr.description AS cause,
       COUNT(*) AS cancellations,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY f.origin_code, YEAR(f.flight_date)), 1) AS pct_of_airport_year
FROM flight f
JOIN cancellation_reason cr ON cr.code = f.cancellation_code
WHERE f.cancelled = 1
  AND f.origin_code IN {LA_LIST}
GROUP BY f.origin_code, YEAR(f.flight_date), cr.description
ORDER BY airport, year, cancellations DESC""",
    "params": {},
}

# Q8 has two equivalent formulations so the experiments can compare them.
Q8_BUCKET = """CASE
           WHEN {col} < 15 THEN '0. On time (<15)'
           WHEN {col} < 30 THEN '1. 15-29 min late'
           WHEN {col} < 60 THEN '2. 30-59 min late'
           WHEN {col} < 120 THEN '3. 60-119 min late'
           ELSE '4. 120+ min late'
       END"""

QUERIES["Q8"] = {
    "title": "Delay propagation at LAX (self-join)",
    "question": "When a plane lands late at LAX, how late is that same plane's next departure from LAX? (Self-join version: defaults to one month because it is slow, see experiment E10. Use the LAG version for longer ranges.)",
    # For each arrival a, find the same tail's FIRST LAX departure d within 12 hours
    # (NOT EXISTS rules out any earlier departure in between).
    "sql": f"""
SELECT {Q8_BUCKET.format(col='a.arr_delay_min')} AS inbound_arrival,
       COUNT(*) AS turns,
       ROUND(AVG(d.dep_delay_min), 1) AS avg_next_dep_delay_min,
       ROUND(100 * AVG(d.dep_delay_min >= 15), 1) AS next_dep_delayed_pct
FROM flight a
JOIN flight d
  ON d.tail_number = a.tail_number
 AND d.origin_code = 'LAX'
 AND d.cancelled = 0
 AND d.sched_dep > a.sched_arr
 AND d.sched_dep <= a.sched_arr + INTERVAL 12 HOUR
WHERE a.dest_code = 'LAX'
  AND a.arr_delay_min IS NOT NULL
  AND a.flight_date BETWEEN %(start_date)s AND %(end_date)s
  AND NOT EXISTS (
        SELECT 1 FROM flight x
        WHERE x.tail_number = a.tail_number
          AND x.origin_code = 'LAX'
          AND x.cancelled = 0
          AND x.sched_dep > a.sched_arr
          AND x.sched_dep < d.sched_dep)
GROUP BY inbound_arrival
ORDER BY inbound_arrival""",
    "params": {"start_date": "2024-01-01", "end_date": "2024-01-31"},
}

QUERIES["Q8_window"] = {
    "title": "Delay propagation at LAX (LAG window function)",
    "question": "Same as Q8, written with the LAG window function instead of a self-join.",
    # Put every LAX arrival and departure of each plane on one timeline, sort it per
    # tail number, and look one row back (LAG) from each departure.
    "sql": f"""
WITH lax_events AS (
    SELECT tail_number, 'ARR' AS kind, sched_arr AS event_time, arr_delay_min AS delay_min
    FROM flight
    WHERE dest_code = 'LAX' AND arr_delay_min IS NOT NULL AND tail_number IS NOT NULL
      AND flight_date BETWEEN %(start_date)s AND %(end_date)s
    UNION ALL
    SELECT tail_number, 'DEP', sched_dep, dep_delay_min
    FROM flight
    WHERE origin_code = 'LAX' AND cancelled = 0 AND tail_number IS NOT NULL
      AND flight_date BETWEEN %(start_date)s AND DATE_ADD(%(end_date)s, INTERVAL 1 DAY)
),
timeline AS (
    SELECT kind, event_time, delay_min,
           LAG(kind)       OVER w AS prev_kind,
           LAG(event_time) OVER w AS prev_time,
           LAG(delay_min)  OVER w AS prev_delay
    FROM lax_events
    WINDOW w AS (PARTITION BY tail_number ORDER BY event_time)
)
SELECT {Q8_BUCKET.format(col='prev_delay')} AS inbound_arrival,
       COUNT(*) AS turns,
       ROUND(AVG(delay_min), 1) AS avg_next_dep_delay_min,
       ROUND(100 * AVG(delay_min >= 15), 1) AS next_dep_delayed_pct
FROM timeline
WHERE kind = 'DEP' AND prev_kind = 'ARR'
  AND event_time <= prev_time + INTERVAL 12 HOUR
GROUP BY inbound_arrival
ORDER BY inbound_arrival""",
    "params": {"start_date": "2024-01-01", "end_date": "2024-12-31"},
}

QUERIES["Q9"] = {
    "title": "Delay by aircraft model",
    "question": "Do particular aircraft models (or older aircraft) run later than others?",
    "sql": """
SELECT m.manufacturer, m.model,
       COUNT(*) AS flights,
       COUNT(DISTINCT a.tail_number) AS aircraft,
       ROUND(AVG(YEAR(f.flight_date) - a.year_mfr), 1) AS avg_age_years,
       ROUND(AVG(f.dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100 * AVG(f.arr_delay_min >= 15), 1) AS arr_delayed_15_pct
FROM flight f
JOIN aircraft a ON a.tail_number = f.tail_number
JOIN aircraft_model m ON m.model_code = a.model_code
WHERE f.cancelled = 0
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
GROUP BY m.manufacturer, m.model
HAVING COUNT(*) >= %(min_flights)s
ORDER BY avg_dep_delay_min DESC""",
    "params": {"start_date": "2023-01-01", "end_date": "2025-12-31", "min_flights": 1000},
}

QUERIES["Q9_age"] = {
    "title": "Delay by aircraft age",
    "question": "Do older aircraft run later? (Q9 grouped by age bucket instead of model.)",
    "sql": """
SELECT CASE
           WHEN YEAR(f.flight_date) - a.year_mfr < 5  THEN '0-4 years'
           WHEN YEAR(f.flight_date) - a.year_mfr < 10 THEN '5-9 years'
           WHEN YEAR(f.flight_date) - a.year_mfr < 15 THEN '10-14 years'
           WHEN YEAR(f.flight_date) - a.year_mfr < 20 THEN '15-19 years'
           ELSE '20+ years'
       END AS aircraft_age,
       COUNT(*) AS flights,
       ROUND(AVG(f.dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100 * AVG(f.arr_delay_min >= 15), 1) AS arr_delayed_15_pct
FROM flight f
JOIN aircraft a ON a.tail_number = f.tail_number
WHERE f.cancelled = 0
  AND a.year_mfr IS NOT NULL
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
GROUP BY aircraft_age
HAVING COUNT(*) >= %(min_flights)s
ORDER BY MIN(YEAR(f.flight_date) - a.year_mfr)""",
    "params": {"start_date": "2023-01-01", "end_date": "2025-12-31", "min_flights": 1000},
}

QUERIES["Q10"] = {
    "title": "Single flight lookup",
    "question": "What happened to one specific flight: its status, delay, delay causes, and the weather at departure and arrival?",
    "sql": """
SELECT f.flight_id, f.flight_date, c.carrier_name, f.flight_number, f.tail_number,
       f.origin_code, o.airport_name AS origin_name, f.dest_code, ds.airport_name AS dest_name,
       f.sched_dep, f.sched_arr, f.dep_delay_min, f.arr_delay_min,
       f.cancelled, cr.description AS cancellation_reason, f.diverted,
       dc.carrier_min, dc.weather_min, dc.nas_min, dc.security_min, dc.late_aircraft_min,
       wo.temperature_c AS dep_temp_c, wo.precip_mm AS dep_precip_mm, wo.wind_gust_kmh AS dep_gust_kmh,
       wd.temperature_c AS arr_temp_c, wd.precip_mm AS arr_precip_mm, wd.wind_gust_kmh AS arr_gust_kmh
FROM flight f
JOIN carrier c ON c.carrier_code = f.carrier_code
JOIN airport o ON o.airport_code = f.origin_code
JOIN airport ds ON ds.airport_code = f.dest_code
LEFT JOIN cancellation_reason cr ON cr.code = f.cancellation_code
LEFT JOIN delay_cause dc ON dc.flight_id = f.flight_id
LEFT JOIN weather_hour wo
       ON wo.airport_code = f.origin_code
      AND wo.obs_time = f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE
LEFT JOIN weather_hour wd
       ON wd.airport_code = f.dest_code
      AND wd.obs_time = f.sched_arr - INTERVAL MINUTE(f.sched_arr) MINUTE
WHERE f.flight_date = %(flight_date)s
  AND f.carrier_code = %(carrier)s
  AND f.flight_number = %(flight_number)s
  AND f.origin_code = %(origin)s""",
    "params": {"flight_date": "2024-02-04", "carrier": "WN", "flight_number": 3019, "origin": "BUR"},
}

QUERIES["Q11"] = {
    "title": "Destinations with the highest cancellation rates",
    "question": "Which destinations from the LA region have the highest cancellation rates?",
    "sql": f"""
SELECT f.dest_code, a.airport_name, a.city, a.state,
       COUNT(*) AS flights,
       SUM(f.cancelled) AS cancelled,
       ROUND(100 * AVG(f.cancelled), 2) AS cancel_pct
FROM flight f
JOIN airport a ON a.airport_code = f.dest_code
WHERE f.origin_code IN {LA_LIST}
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
  AND (%(carrier)s = 'ALL' OR f.carrier_code = %(carrier)s)
GROUP BY f.dest_code, a.airport_name, a.city, a.state
HAVING COUNT(*) >= %(min_flights)s
ORDER BY cancel_pct DESC
LIMIT 15""",
    "params": {"carrier": "ALL", "start_date": "2023-01-01", "end_date": "2025-12-31", "min_flights": 500},
}


def render_sql(sql, params):
    # Fill in parameters as SQL literals so the query can be shown or pasted into
    # the mysql client. (The app itself always sends parameters separately.)
    text = sql
    for name in params:
        value = params[name]
        if isinstance(value, str):
            literal = "'" + value.replace("'", "''") + "'"
        else:
            literal = str(value)
        text = text.replace(f"%({name})s", literal)
    return text.strip()


def print_sql(key):
    # Used when writing the report: prints one query with its default parameters
    q = QUERIES[key]
    print(render_sql(q["sql"], q["params"]))


def write_queries_sql(path):
    with open(path, "w") as f:
        f.write("-- DSCI 551 Project: query workload Q1-Q11 (generated from scripts/queries.py)\n")
        f.write("-- Parameters are filled in with their default values.\n")
        f.write("USE la_flights;\n\n")
        for key in QUERIES:
            q = QUERIES[key]
            f.write(f"-- {key}: {q['title']}\n")
            f.write(f"-- Question: {q['question']}\n")
            f.write(render_sql(q["sql"], q["params"]) + ";\n\n")


if __name__ == "__main__":
    out_path = os.path.join(os.path.dirname(__file__), "..", "sql", "queries.sql")
    write_queries_sql(out_path)
    print("Wrote", out_path)

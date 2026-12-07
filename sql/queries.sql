-- DSCI 551 Project: query workload Q1-Q11 (generated from scripts/queries.py)
-- Parameters are filled in with their default values.
USE la_flights;

-- Q1: On-time departure rate by airport and month
-- Question: Which LA airport has the best on-time departure rate each month, and how does it change by season?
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
WHERE f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
  AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
  AND f.cancelled = 0
  AND ('ALL' = 'ALL' OR f.carrier_code = 'ALL')
GROUP BY f.origin_code, month, season
ORDER BY f.origin_code, month;

-- Q2: Most reliable airline on a route
-- Question: On a given route (for example BUR -> LAS or LAX -> SFO), which airline is most reliable?
SELECT c.carrier_name,
       COUNT(*) AS flights,
       ROUND(AVG(f.arr_delay_min), 1) AS avg_arr_delay_min,
       ROUND(100 * AVG(f.arr_delay_min < 15), 1) AS on_time_arrival_pct
FROM flight f
JOIN carrier c ON c.carrier_code = f.carrier_code
WHERE f.origin_code = 'LAX'
  AND f.dest_code = 'SFO'
  AND f.arr_delay_min IS NOT NULL
GROUP BY c.carrier_name
HAVING COUNT(*) >= 30
ORDER BY on_time_arrival_pct DESC;

-- Q3: Departure delay by hour of day
-- Question: At each airport, which hour of the day has the worst average departure delay?
WITH hourly AS (
    SELECT f.origin_code AS airport,
           HOUR(f.sched_dep) AS dep_hour,
           COUNT(*) AS departures,
           AVG(f.dep_delay_min) AS avg_dep_delay
    FROM flight f
    WHERE f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
      AND f.cancelled = 0
      AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
      AND ('ALL' = 'ALL' OR f.carrier_code = 'ALL')
    GROUP BY f.origin_code, HOUR(f.sched_dep)
    HAVING COUNT(*) >= 100
)
SELECT airport, dep_hour, departures,
       ROUND(avg_dep_delay, 1) AS avg_dep_delay_min,
       RANK() OVER (PARTITION BY airport ORDER BY avg_dep_delay DESC) AS rank_worst
FROM hourly
ORDER BY airport, dep_hour;

-- Q4: 20 most-delayed flights at an airport
-- Question: What were the 20 most-delayed flights (by arrival delay) departing a chosen airport during a chosen period?
SELECT f.flight_date, f.carrier_code, f.flight_number, f.origin_code, f.dest_code,
       f.sched_dep, f.dep_delay_min, f.arr_delay_min
FROM flight f
WHERE f.origin_code = 'LGB'
  AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'
  AND ('ALL' = 'ALL' OR f.carrier_code = 'ALL')
ORDER BY f.arr_delay_min DESC
LIMIT 20;

-- Q5: Delays and cancellations in rain or gusty wind
-- Question: When it is raining or gusty at departure time, how much do delays and cancellations rise compared with dry, calm hours?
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
WHERE f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
  AND ('ALL' = 'ALL' OR f.carrier_code = 'ALL')
GROUP BY weather_condition
ORDER BY weather_condition;

-- Q6: Reported weather delays vs. actual weather
-- Question: How often do airlines report a weather delay at an LA airport when the weather data shows no rain and light wind?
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
  AND f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
  AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY f.origin_code
ORDER BY benign_pct DESC;

-- Q7: Leading cancellation causes by airport and year
-- Question: What are the leading causes of cancellation at each LA airport, by year?
SELECT f.origin_code AS airport,
       YEAR(f.flight_date) AS year,
       cr.description AS cause,
       COUNT(*) AS cancellations,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY f.origin_code, YEAR(f.flight_date)), 1) AS pct_of_airport_year
FROM flight f
JOIN cancellation_reason cr ON cr.code = f.cancellation_code
WHERE f.cancelled = 1
  AND f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
GROUP BY f.origin_code, YEAR(f.flight_date), cr.description
ORDER BY airport, year, cancellations DESC;

-- Q8: Delay propagation at LAX (self-join)
-- Question: When a plane lands late at LAX, how late is that same plane's next departure from LAX? (Self-join version: defaults to one month because it is slow, see experiment E10. Use the LAG version for longer ranges.)
SELECT CASE
           WHEN a.arr_delay_min < 15 THEN '0. On time (<15)'
           WHEN a.arr_delay_min < 30 THEN '1. 15-29 min late'
           WHEN a.arr_delay_min < 60 THEN '2. 30-59 min late'
           WHEN a.arr_delay_min < 120 THEN '3. 60-119 min late'
           ELSE '4. 120+ min late'
       END AS inbound_arrival,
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
  AND a.flight_date BETWEEN '2024-01-01' AND '2024-01-31'
  AND NOT EXISTS (
        SELECT 1 FROM flight x
        WHERE x.tail_number = a.tail_number
          AND x.origin_code = 'LAX'
          AND x.cancelled = 0
          AND x.sched_dep > a.sched_arr
          AND x.sched_dep < d.sched_dep)
GROUP BY inbound_arrival
ORDER BY inbound_arrival;

-- Q8_window: Delay propagation at LAX (LAG window function)
-- Question: Same as Q8, written with the LAG window function instead of a self-join.
WITH lax_events AS (
    SELECT tail_number, 'ARR' AS kind, sched_arr AS event_time, arr_delay_min AS delay_min
    FROM flight
    WHERE dest_code = 'LAX' AND arr_delay_min IS NOT NULL AND tail_number IS NOT NULL
      AND flight_date BETWEEN '2024-01-01' AND '2024-12-31'
    UNION ALL
    SELECT tail_number, 'DEP', sched_dep, dep_delay_min
    FROM flight
    WHERE origin_code = 'LAX' AND cancelled = 0 AND tail_number IS NOT NULL
      AND flight_date BETWEEN '2024-01-01' AND DATE_ADD('2024-12-31', INTERVAL 1 DAY)
),
timeline AS (
    SELECT kind, event_time, delay_min,
           LAG(kind)       OVER w AS prev_kind,
           LAG(event_time) OVER w AS prev_time,
           LAG(delay_min)  OVER w AS prev_delay
    FROM lax_events
    WINDOW w AS (PARTITION BY tail_number ORDER BY event_time)
)
SELECT CASE
           WHEN prev_delay < 15 THEN '0. On time (<15)'
           WHEN prev_delay < 30 THEN '1. 15-29 min late'
           WHEN prev_delay < 60 THEN '2. 30-59 min late'
           WHEN prev_delay < 120 THEN '3. 60-119 min late'
           ELSE '4. 120+ min late'
       END AS inbound_arrival,
       COUNT(*) AS turns,
       ROUND(AVG(delay_min), 1) AS avg_next_dep_delay_min,
       ROUND(100 * AVG(delay_min >= 15), 1) AS next_dep_delayed_pct
FROM timeline
WHERE kind = 'DEP' AND prev_kind = 'ARR'
  AND event_time <= prev_time + INTERVAL 12 HOUR
GROUP BY inbound_arrival
ORDER BY inbound_arrival;

-- Q9: Delay by aircraft model
-- Question: Do particular aircraft models (or older aircraft) run later than others?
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
  AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY m.manufacturer, m.model
HAVING COUNT(*) >= 1000
ORDER BY avg_dep_delay_min DESC;

-- Q9_age: Delay by aircraft age
-- Question: Do older aircraft run later? (Q9 grouped by age bucket instead of model.)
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
  AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY aircraft_age
HAVING COUNT(*) >= 1000
ORDER BY MIN(YEAR(f.flight_date) - a.year_mfr);

-- Q10: Single flight lookup
-- Question: What happened to one specific flight: its status, delay, delay causes, and the weather at departure and arrival?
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
WHERE f.flight_date = '2024-02-04'
  AND f.carrier_code = 'WN'
  AND f.flight_number = 3019
  AND f.origin_code = 'BUR';

-- Q11: Destinations with the highest cancellation rates
-- Question: Which destinations from the LA region have the highest cancellation rates?
SELECT f.dest_code, a.airport_name, a.city, a.state,
       COUNT(*) AS flights,
       SUM(f.cancelled) AS cancelled,
       ROUND(100 * AVG(f.cancelled), 2) AS cancel_pct
FROM flight f
JOIN airport a ON a.airport_code = f.dest_code
WHERE f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
  AND f.flight_date BETWEEN '2023-01-01' AND '2025-12-31'
  AND ('ALL' = 'ALL' OR f.carrier_code = 'ALL')
GROUP BY f.dest_code, a.airport_name, a.city, a.state
HAVING COUNT(*) >= 500
ORDER BY cancel_pct DESC
LIMIT 15;


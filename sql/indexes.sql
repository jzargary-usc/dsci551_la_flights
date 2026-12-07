-- =====================================================================
-- indexes.sql - the FINAL physical design for the `flight` table,
-- chosen from the before/after experiments in experiments/results/.
-- Applied by scripts/04_load_mysql.py right after the bulk load
-- (building indexes once after loading is faster than maintaining
-- them row by row during the load).
-- =====================================================================
USE la_flights;

-- The scheduled departure hour, used to match a flight to weather_hour.
-- VIRTUAL = computed when read, stored only inside the index below.
-- A join must name this column to use both parts of the index. Writing the
-- original expression instead only used the origin_code part (E8).
ALTER TABLE flight
  ADD COLUMN sched_dep_hour DATETIME
  AS (sched_dep - INTERVAL MINUTE(sched_dep) MINUTE) VIRTUAL;

-- One-airport date lookups, such as the app's flight list and the E1 query:
-- equality column first, range column second (experiment E1).
-- Q1, Q3 and Q11 read all five LA airports (half the table), so MySQL scans instead (E14).
-- It also replaces the index MySQL auto-created for the origin_code foreign key.
CREATE INDEX ix_flight_origin_date ON flight (origin_code, flight_date);

-- Q2: covering index, the route query is answered from the index alone (E3).
CREATE INDEX ix_flight_route_cover ON flight (origin_code, dest_code, carrier_code, arr_delay_min);

-- Q4: rows come out already sorted by arrival delay, so no filesort and the
-- scan stops after 20 qualifying rows (E4). Also gives MAX(arr_delay) per airport
-- with a loose index scan (E6).
CREATE INDEX ix_flight_origin_arr ON flight (origin_code, arr_delay_min);

-- Per-aircraft timeline (tail_number, then time). It replaces the auto-created
-- index for the tail_number foreign key and drives Q9 when a filter on aircraft
-- model makes aircraft_model the outer table (E9).
-- NOTE (E10): for the Q8 self-join this index did NOT help. MySQL switched from a
-- hash join (~2 s) to an index nested-loop with a correlated NOT EXISTS (~28-44 s).
-- The LAG window version (< 1 s per month) is the better way to write Q8.
CREATE INDEX ix_flight_tail_dep ON flight (tail_number, sched_dep);

-- Weather-driven joins (rainy hours -> their flights) probe flight by
-- (airport, hour) instead of scanning every flight at that airport (E8).
CREATE INDEX ix_flight_origin_dephour ON flight (origin_code, sched_dep_hour);

-- Histograms: statistics for NON-indexed columns, so the optimizer knows that
-- rainy / gusty hours are rare and can choose weather as the driving table (E2, E8).
ANALYZE TABLE weather_hour UPDATE HISTOGRAM ON precip_mm, wind_gust_kmh WITH 64 BUCKETS;
ANALYZE TABLE flight;

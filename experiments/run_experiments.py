"""
Physical-design and query-processing experiments.

Every experiment follows the same loop:
    EXPLAIN / EXPLAIN ANALYZE -> interpret -> change the physical design -> rerun -> compare

WHY we use a separate table "flight_lab":
    MySQL automatically creates an index for every FOREIGN KEY column (origin_code,
    dest_code, carrier_code, tail_number, cancellation_code) and for the UNIQUE key.
    That means the real `flight` table can never have "no index on origin_code", which
    would spoil every "before" measurement. flight_lab is an exact copy of the flight
    rows with ONLY the primary key, so each design below controls exactly which
    secondary indexes exist. weather_lab is likewise a copy of weather_hour with no
    index at all (not even a primary key).

For each design and query we record:
    - EXPLAIN (traditional): access type, key, estimated rows, filtered %, Extra
    - EXPLAIN ANALYZE (tree): actual rows, loops and time per plan step
    - timings: the first run, plus the median of 5 more ("warm" buffer pool) runs
    - counters: Handler_read_* (rows touched by each access method),
      Innodb_buffer_pool_reads (pages that had to come from disk), Sort_merge_passes,
      Created_tmp_tables.

Output: experiments/results/results.json and experiments/results/results.md

Run:  python experiments/run_experiments.py            (all experiments)
      python experiments/run_experiments.py E4 E5      (only some)
"""
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import config  # noqa: E402

RESULTS_DIR = os.path.join(HERE, "results")
WARM_RUNS = 5
TIMEOUT_MS = 180000   # stop any single SELECT after 3 minutes

COUNTERS = [
    "Handler_read_first", "Handler_read_key", "Handler_read_last", "Handler_read_next",
    "Handler_read_prev", "Handler_read_rnd", "Handler_read_rnd_next",
    "Sort_merge_passes", "Sort_rows", "Sort_scan", "Sort_range",
    "Created_tmp_tables", "Created_tmp_disk_tables",
]

HOUR_EXPR = "f.sched_dep - INTERVAL MINUTE(f.sched_dep) MINUTE"


# ---------------------------------------------------------------------------
# Setup helpers
# ---------------------------------------------------------------------------

def setup_lab_tables(cursor):
    """Create flight_lab / weather_lab once (skipped if they already exist and are full)."""
    cursor.execute("SELECT COUNT(*) FROM flight")
    flight_rows = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM information_schema.tables "
                   "WHERE table_schema = DATABASE() AND table_name = 'flight_lab'")
    exists = cursor.fetchone()[0] == 1
    if exists:
        cursor.execute("SELECT COUNT(*) FROM flight_lab")
        if cursor.fetchone()[0] == flight_rows:
            print("flight_lab already up to date")
            return
        cursor.execute("DROP TABLE flight_lab")

    print("Creating flight_lab (copy of flight with only a primary key)...")
    cursor.execute("""
        CREATE TABLE flight_lab (
            flight_id          INT UNSIGNED NOT NULL,
            flight_date        DATE NOT NULL,
            carrier_code       VARCHAR(3) NOT NULL,
            flight_number      SMALLINT UNSIGNED NOT NULL,
            tail_number        VARCHAR(7) NULL,
            origin_code        CHAR(3) NOT NULL,
            dest_code          CHAR(3) NOT NULL,
            sched_dep          DATETIME NOT NULL,
            sched_arr          DATETIME NOT NULL,
            dep_delay_min      SMALLINT NULL,
            arr_delay_min      SMALLINT NULL,
            taxi_out_min       SMALLINT NULL,
            taxi_in_min        SMALLINT NULL,
            air_time_min       SMALLINT NULL,
            distance_mi        SMALLINT NULL,
            cancelled          BOOLEAN NOT NULL,
            cancellation_code  CHAR(1) NULL,
            diverted           BOOLEAN NOT NULL,
            -- VIRTUAL generated column: computed on read, takes no space until indexed
            sched_dep_hour     DATETIME AS (sched_dep - INTERVAL MINUTE(sched_dep) MINUTE) VIRTUAL,
            PRIMARY KEY (flight_id)
        )""")
    cursor.execute("""
        INSERT INTO flight_lab (flight_id, flight_date, carrier_code, flight_number, tail_number,
            origin_code, dest_code, sched_dep, sched_arr, dep_delay_min, arr_delay_min,
            taxi_out_min, taxi_in_min, air_time_min, distance_mi, cancelled, cancellation_code, diverted)
        SELECT flight_id, flight_date, carrier_code, flight_number, tail_number,
            origin_code, dest_code, sched_dep, sched_arr, dep_delay_min, arr_delay_min,
            taxi_out_min, taxi_in_min, air_time_min, distance_mi, cancelled, cancellation_code, diverted
        FROM flight""")

    cursor.execute("DROP TABLE IF EXISTS weather_lab")
    # CREATE ... AS SELECT copies the data but NOT the primary key or any index
    cursor.execute("CREATE TABLE weather_lab AS SELECT * FROM weather_hour")
    cursor.execute("ANALYZE TABLE flight_lab")
    cursor.fetchall()
    cursor.execute("ANALYZE TABLE weather_lab")
    cursor.fetchall()


def drop_secondary_indexes(cursor, table):
    cursor.execute("SELECT DISTINCT index_name FROM information_schema.statistics "
                   "WHERE table_schema = DATABASE() AND table_name = %s AND index_name <> 'PRIMARY'",
                   (table,))
    names = []
    for row in cursor.fetchall():
        names.append(row[0])
    for name in names:
        cursor.execute(f"DROP INDEX `{name}` ON {table}")


def apply_design(cursor, statements):
    drop_secondary_indexes(cursor, "flight_lab")
    for statement in statements:
        cursor.execute(statement)
    # Fresh statistics so every design is judged with accurate numbers
    cursor.execute("ANALYZE TABLE flight_lab")
    cursor.fetchall()


# ---------------------------------------------------------------------------
# Measurement helpers
# ---------------------------------------------------------------------------

def read_counters(cursor):
    values = {}
    cursor.execute("SHOW SESSION STATUS")
    for name, value in cursor.fetchall():
        if name in COUNTERS:
            values[name] = int(value)
    cursor.execute("SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read%'")
    for name, value in cursor.fetchall():
        if name in ("Innodb_buffer_pool_reads", "Innodb_buffer_pool_read_requests"):
            values[name] = int(value)
    return values


def explain(cursor, sql, params):
    cursor.execute("EXPLAIN " + sql, params)
    columns = cursor.column_names
    plan = []
    for row in cursor.fetchall():
        step = {}
        for i in range(len(columns)):
            value = row[i]
            if value is not None and not isinstance(value, (int, float, str)):
                value = str(value)
            step[columns[i]] = value
        plan.append(step)
    return plan


def explain_analyze(cursor, sql, params):
    try:
        cursor.execute("EXPLAIN ANALYZE " + sql, params)
        text = ""
        for row in cursor.fetchall():
            text = text + row[0]
        return text
    except Exception as error:
        return f"(EXPLAIN ANALYZE failed or timed out: {error})"


def timed_run(cursor, sql, params):
    """Run the query once, fetch all rows. Returns (seconds, row_count, counter deltas)."""
    before = read_counters(cursor)
    start = time.perf_counter()
    try:
        cursor.execute(sql, params)
        rows = cursor.fetchall()
    except Exception as error:
        if "maximum statement execution time exceeded" in str(error).lower():
            return None, 0, {}
        raise
    seconds = time.perf_counter() - start
    after = read_counters(cursor)
    deltas = {}
    for name in after:
        # SHOW STATUS itself touches a few rows, but that noise is tiny and constant
        deltas[name] = after[name] - before.get(name, 0)
    return seconds, len(rows), deltas


def measure(cursor, label, sql, params, warm_runs=WARM_RUNS, analyze=True):
    print(f"    {label}", flush=True)
    result = {"label": label, "sql": sql, "params": params}
    result["explain"] = explain(cursor, sql, params)
    first_seconds, row_count, first_counters = timed_run(cursor, sql, params)
    result["first_run_s"] = first_seconds
    result["rows_returned"] = row_count
    result["counters"] = first_counters
    warm = []
    if first_seconds is not None:
        for i in range(warm_runs):
            seconds, count, counters = timed_run(cursor, sql, params)
            if seconds is not None:
                warm.append(seconds)
    result["warm_runs_s"] = warm
    if len(warm) > 0:
        result["warm_median_s"] = statistics.median(warm)
    else:
        result["warm_median_s"] = None
    if analyze and first_seconds is not None:
        result["explain_analyze"] = explain_analyze(cursor, sql, params)
    else:
        result["explain_analyze"] = "(skipped: query timed out)" if first_seconds is None else "(skipped)"
    return result


# ---------------------------------------------------------------------------
# The experiments
# ---------------------------------------------------------------------------

def e1_selectivity(cursor):
    """Q1/Q4 core: one airport + one year. Five index designs x two airports (LAX vs LGB)."""
    sql = """
SELECT COUNT(*) AS departures, AVG(f.dep_delay_min) AS avg_dep_delay,
       AVG(f.dep_delay_min < 15) AS on_time_rate
FROM flight_lab f
WHERE f.origin_code = %(airport)s
  AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'"""
    designs = [
        ("no index", []),
        ("INDEX(origin_code)", ["CREATE INDEX ix_origin ON flight_lab (origin_code)"]),
        ("INDEX(flight_date)", ["CREATE INDEX ix_date ON flight_lab (flight_date)"]),
        ("INDEX(origin_code, flight_date)", ["CREATE INDEX ix_origin_date ON flight_lab (origin_code, flight_date)"]),
        ("INDEX(flight_date, origin_code)", ["CREATE INDEX ix_date_origin ON flight_lab (flight_date, origin_code)"]),
    ]
    results = []
    for design_name, statements in designs:
        print(f"  design: {design_name}")
        apply_design(cursor, statements)
        for airport in ["LGB", "LAX"]:
            r = measure(cursor, f"{design_name} | {airport}", sql, {"airport": airport})
            r["design"] = design_name
            r["airport"] = airport
            results.append(r)
    # Forced index for LAX: what would happen if MySQL used the index anyway?
    print("  design: INDEX(origin_code) forced for LAX")
    apply_design(cursor, ["CREATE INDEX ix_origin ON flight_lab (origin_code)"])
    forced_sql = sql.replace("FROM flight_lab f", "FROM flight_lab f FORCE INDEX (ix_origin)")
    for airport in ["LGB", "LAX"]:
        r = measure(cursor, f"INDEX(origin_code) FORCED | {airport}", forced_sql, {"airport": airport})
        r["design"] = "INDEX(origin_code) FORCED"
        r["airport"] = airport
        results.append(r)
    ignored_sql = sql.replace("FROM flight_lab f", "FROM flight_lab f IGNORE INDEX (ix_origin)")
    for airport in ["LGB", "LAX"]:
        r = measure(cursor, f"INDEX(origin_code) IGNORED | {airport}", ignored_sql, {"airport": airport})
        r["design"] = "INDEX(origin_code) IGNORED"
        r["airport"] = airport
        results.append(r)
    # Share of rows per airport, to tie the plan choice to selectivity
    cursor.execute("SELECT origin_code, COUNT(*), ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM flight_lab), 2) "
                   "FROM flight_lab GROUP BY origin_code ORDER BY COUNT(*) DESC LIMIT 8")
    shares = []
    for row in cursor.fetchall():
        shares.append([row[0], row[1], float(row[2])])
    return {"results": results, "origin_shares": shares}


def e2_histogram(cursor):
    """Optimizer row estimates for a NON-indexed column, before and after a histogram."""
    apply_design(cursor, [])
    cursor.execute("ANALYZE TABLE flight_lab DROP HISTOGRAM ON origin_code")
    cursor.fetchall()
    sql = "SELECT COUNT(*) FROM flight_lab f WHERE f.origin_code = %(airport)s AND f.dep_delay_min > 60"
    results = []
    for phase in ["no histogram", "histogram on origin_code"]:
        if phase != "no histogram":
            cursor.execute("ANALYZE TABLE flight_lab UPDATE HISTOGRAM ON origin_code WITH 128 BUCKETS")
            cursor.fetchall()
        for airport in ["LGB", "LAX"]:
            r = measure(cursor, f"{phase} | {airport}", sql, {"airport": airport}, warm_runs=1)
            r["design"] = phase
            r["airport"] = airport
            results.append(r)
    # Effect on a join: which table drives when the estimate for LGB changes?
    join_sql = """
SELECT COUNT(*), AVG(f.dep_delay_min)
FROM flight_lab f JOIN weather_hour w
  ON w.airport_code = f.origin_code AND w.obs_time = f.sched_dep_hour
WHERE f.origin_code = 'LGB' AND w.precip_mm > 2"""
    for phase in ["histogram on origin_code", "no histogram"]:
        if phase == "no histogram":
            cursor.execute("ANALYZE TABLE flight_lab DROP HISTOGRAM ON origin_code")
            cursor.fetchall()
        r = measure(cursor, f"join | {phase}", join_sql, {}, warm_runs=3)
        r["design"] = "join: " + phase
        results.append(r)
    return {"results": results}


def e3_covering(cursor):
    """Q2 route reliability: no index vs (origin,dest) vs covering index."""
    sql = """
SELECT c.carrier_name, COUNT(*) AS flights,
       ROUND(AVG(f.arr_delay_min), 1) AS avg_arr_delay_min,
       ROUND(100 * AVG(f.arr_delay_min < 15), 1) AS on_time_arrival_pct
FROM flight_lab f
JOIN carrier c ON c.carrier_code = f.carrier_code
WHERE f.origin_code = %(origin)s AND f.dest_code = %(dest)s AND f.arr_delay_min IS NOT NULL
GROUP BY c.carrier_name
HAVING COUNT(*) >= 30
ORDER BY on_time_arrival_pct DESC"""
    designs = [
        ("no index", []),
        ("INDEX(origin_code, dest_code)", ["CREATE INDEX ix_route ON flight_lab (origin_code, dest_code)"]),
        ("covering INDEX(origin_code, dest_code, carrier_code, arr_delay_min)",
         ["CREATE INDEX ix_route_cover ON flight_lab (origin_code, dest_code, carrier_code, arr_delay_min)"]),
    ]
    results = []
    for design_name, statements in designs:
        print(f"  design: {design_name}")
        apply_design(cursor, statements)
        for origin, dest in [("LAX", "SFO"), ("BUR", "LAS")]:
            r = measure(cursor, f"{design_name} | {origin}->{dest}", sql, {"origin": origin, "dest": dest})
            r["design"] = design_name
            r["route"] = f"{origin}->{dest}"
            results.append(r)
    return {"results": results}


def e4_order_by(cursor):
    """Q4 top-20: filesort vs. order provided by INDEX(origin_code, arr_delay_min)."""
    sql = """
SELECT f.flight_date, f.carrier_code, f.flight_number, f.origin_code, f.dest_code,
       f.sched_dep, f.dep_delay_min, f.arr_delay_min
FROM flight_lab f
WHERE f.origin_code = %(airport)s AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'
ORDER BY f.arr_delay_min DESC
LIMIT 20"""
    designs = [
        ("no index", []),
        ("INDEX(origin_code, flight_date)", ["CREATE INDEX ix_origin_date ON flight_lab (origin_code, flight_date)"]),
        ("INDEX(origin_code, arr_delay_min)", ["CREATE INDEX ix_origin_arr ON flight_lab (origin_code, arr_delay_min)"]),
        ("both indexes", ["CREATE INDEX ix_origin_date ON flight_lab (origin_code, flight_date)",
                          "CREATE INDEX ix_origin_arr ON flight_lab (origin_code, arr_delay_min)"]),
    ]
    results = []
    for design_name, statements in designs:
        print(f"  design: {design_name}")
        apply_design(cursor, statements)
        for airport in ["LGB", "LAX"]:
            r = measure(cursor, f"{design_name} | {airport}", sql, {"airport": airport})
            r["design"] = design_name
            r["airport"] = airport
            results.append(r)
    return {"results": results}


def e5_external_sort(cursor):
    """Sort ALL LAX departures by arrival delay (no LIMIT) with different sort_buffer_size values."""
    apply_design(cursor, [])
    sql = """
SELECT f.flight_id, f.flight_date, f.carrier_code, f.flight_number, f.dest_code,
       f.sched_dep, f.dep_delay_min, f.arr_delay_min
FROM flight_lab f
WHERE f.origin_code = 'LAX'
ORDER BY f.arr_delay_min DESC"""
    results = []
    for size_label, size_bytes in [("32 KB", 32768), ("256 KB (default)", 262144),
                                   ("2 MB", 2097152), ("64 MB", 67108864)]:
        cursor.execute(f"SET SESSION sort_buffer_size = {size_bytes}")
        r = measure(cursor, f"sort_buffer_size = {size_label}", sql, {}, warm_runs=3)
        r["design"] = size_label
        r["sort_buffer_bytes"] = size_bytes
        results.append(r)
    cursor.execute("SET SESSION sort_buffer_size = DEFAULT")
    return {"results": results}


def e6_group_by(cursor):
    """GROUP BY through a temporary table vs. grouping that follows an index's order."""
    queries = [
        ("GROUP BY carrier (avg dep delay)",
         "SELECT f.carrier_code, COUNT(*), AVG(f.dep_delay_min) FROM flight_lab f GROUP BY f.carrier_code"),
        ("GROUP BY origin, MAX(arr delay)",
         "SELECT f.origin_code, MAX(f.arr_delay_min) FROM flight_lab f GROUP BY f.origin_code"),
    ]
    designs = [
        ("no index", []),
        ("INDEX(carrier_code, dep_delay_min) + INDEX(origin_code, arr_delay_min)",
         ["CREATE INDEX ix_carrier_dep ON flight_lab (carrier_code, dep_delay_min)",
          "CREATE INDEX ix_origin_arr ON flight_lab (origin_code, arr_delay_min)"]),
    ]
    results = []
    for design_name, statements in designs:
        print(f"  design: {design_name}")
        apply_design(cursor, statements)
        for query_label, sql in queries:
            r = measure(cursor, f"{design_name} | {query_label}", sql, {})
            r["design"] = design_name
            r["query"] = query_label
            results.append(r)
    return {"results": results}


def e7_join_algorithms(cursor):
    """Q5 flight JOIN weather: index nested-loop (weather PK) vs hash join (no index)."""
    apply_design(cursor, [])
    base_sql = """
SELECT CASE WHEN w.precip_mm > 0 THEN 'Rain'
            WHEN w.wind_gust_kmh >= 40 THEN 'Gusty'
            ELSE 'Calm' END AS weather_condition,
       COUNT(*), AVG(f.dep_delay_min), AVG(f.cancelled)
FROM flight_lab f
JOIN {weather} w
  ON w.airport_code = f.origin_code
 AND w.obs_time = {hour_expr}
GROUP BY weather_condition"""
    results = []
    cases = [
        ("weather_hour PK (index nested-loop)", "weather_hour", HOUR_EXPR, ""),
        ("weather_lab, no index (hash join)", "weather_lab", HOUR_EXPR, ""),
        ("weather_hour PK, hash join forced (NO_BNL off / NO_INDEX)", "weather_hour", HOUR_EXPR, "NO_INDEX"),
    ]
    for label, table, hour_expr, hint in cases:
        sql = base_sql.format(weather=table, hour_expr=hour_expr)
        if hint == "NO_INDEX":
            sql = sql.replace("SELECT CASE", "SELECT /*+ NO_INDEX(w) */ CASE", 1)
        r = measure(cursor, label, sql, {})
        r["design"] = label
        results.append(r)
    return {"results": results}


def e8_sargable(cursor):
    """Weather-driven join: a function on the join column vs. an indexed generated column."""
    # "Departures from BUR during heavy-rain hours": weather is the selective side,
    # so MySQL wants weather as the OUTER table and to probe flight by (airport, hour).
    function_sql = f"""
SELECT COUNT(*) AS departures, AVG(f.dep_delay_min) AS avg_dep_delay
FROM weather_hour w
JOIN flight_lab f
  ON f.origin_code = w.airport_code
 AND {HOUR_EXPR} = w.obs_time
WHERE w.airport_code = 'BUR' AND w.precip_mm >= 1"""
    range_sql = """
SELECT COUNT(*) AS departures, AVG(f.dep_delay_min) AS avg_dep_delay
FROM weather_hour w
JOIN flight_lab f
  ON f.origin_code = w.airport_code
 AND f.sched_dep >= w.obs_time AND f.sched_dep < w.obs_time + INTERVAL 1 HOUR
WHERE w.airport_code = 'BUR' AND w.precip_mm >= 1"""
    generated_sql = """
SELECT COUNT(*) AS departures, AVG(f.dep_delay_min) AS avg_dep_delay
FROM weather_hour w
JOIN flight_lab f
  ON f.origin_code = w.airport_code
 AND f.sched_dep_hour = w.obs_time
WHERE w.airport_code = 'BUR' AND w.precip_mm >= 1"""
    results = []
    print("  design: INDEX(origin_code, sched_dep)")
    apply_design(cursor, ["CREATE INDEX ix_origin_dep ON flight_lab (origin_code, sched_dep)"])
    for label, sql in [("function on sched_dep in join", function_sql),
                       ("sargable range rewrite", range_sql)]:
        r = measure(cursor, f"INDEX(origin_code, sched_dep) | {label}", sql, {})
        r["design"] = "INDEX(origin_code, sched_dep)"
        r["query"] = label
        results.append(r)
    print("  design: INDEX(origin_code, sched_dep_hour) on generated column")
    apply_design(cursor, ["CREATE INDEX ix_origin_dephour ON flight_lab (origin_code, sched_dep_hour)"])
    for label, sql in [("generated column in join", generated_sql),
                       ("original function expression in join", function_sql)]:
        r = measure(cursor, f"INDEX(origin_code, sched_dep_hour) | {label}", sql, {})
        r["design"] = "INDEX(origin_code, sched_dep_hour)"
        r["query"] = label
        results.append(r)

    # Without statistics on precip_mm the optimizer guesses how many hours are rainy,
    # so it may still drive from flight. A histogram tells it rain >= 1 mm is rare,
    # which should make weather the outer table. Repeat both index designs with it.
    cursor.execute("ANALYZE TABLE weather_hour UPDATE HISTOGRAM ON precip_mm WITH 64 BUCKETS")
    cursor.fetchall()
    for label, sql in [("generated column in join", generated_sql),
                       ("original function expression in join", function_sql)]:
        r = measure(cursor, f"INDEX(origin_code, sched_dep_hour) + precip histogram | {label}", sql, {})
        r["design"] = "INDEX(origin_code, sched_dep_hour) + histogram"
        r["query"] = label
        results.append(r)
    print("  design: INDEX(origin_code, sched_dep) + precip histogram")
    apply_design(cursor, ["CREATE INDEX ix_origin_dep ON flight_lab (origin_code, sched_dep)"])
    for label, sql in [("function on sched_dep in join", function_sql),
                       ("sargable range rewrite", range_sql)]:
        r = measure(cursor, f"INDEX(origin_code, sched_dep) + precip histogram | {label}", sql, {})
        r["design"] = "INDEX(origin_code, sched_dep) + histogram"
        r["query"] = label
        results.append(r)
    cursor.execute("ANALYZE TABLE weather_hour DROP HISTOGRAM ON precip_mm")
    cursor.fetchall()
    return {"results": results}


def e9_join_order(cursor):
    """Q6 / Q9 on the real tables (final design): which table drives, and does a filter change it?"""
    q9 = """
SELECT m.manufacturer, m.model, COUNT(*), AVG(f.dep_delay_min)
FROM flight f
JOIN aircraft a ON a.tail_number = f.tail_number
JOIN aircraft_model m ON m.model_code = a.model_code
WHERE f.cancelled = 0 AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
  {extra}
GROUP BY m.manufacturer, m.model
HAVING COUNT(*) >= 10"""
    q6 = f"""
SELECT f.origin_code, COUNT(*), AVG(w.precip_mm = 0 AND w.wind_gust_kmh < 30)
FROM delay_cause d
JOIN flight f ON f.flight_id = d.flight_id
JOIN weather_hour w ON w.airport_code = f.origin_code AND w.obs_time = {HOUR_EXPR}
WHERE d.weather_min > %(min_weather)s
  AND f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
  AND f.flight_date BETWEEN %(start_date)s AND %(end_date)s
GROUP BY f.origin_code"""
    cases = [
        ("Q9 | 3 years", q9.format(extra=""), {"start_date": "2023-01-01", "end_date": "2025-12-31"}),
        ("Q9 | one week", q9.format(extra=""), {"start_date": "2024-07-01", "end_date": "2024-07-07"}),
        ("Q9 | 3 years, only Embraer models", q9.format(extra="AND m.manufacturer LIKE 'EMBRAER%%'"),
         {"start_date": "2023-01-01", "end_date": "2025-12-31"}),
        ("Q6 | weather_min > 0, 3 years", q6, {"min_weather": 0, "start_date": "2023-01-01", "end_date": "2025-12-31"}),
        ("Q6 | weather_min > 300, 3 years", q6, {"min_weather": 300, "start_date": "2023-01-01", "end_date": "2025-12-31"}),
        ("Q6 | weather_min > 0, one week", q6, {"min_weather": 0, "start_date": "2024-07-01", "end_date": "2024-07-07"}),
    ]
    results = []
    for label, sql, params in cases:
        r = measure(cursor, label, sql, params, warm_runs=3)
        r["design"] = label
        order = []
        for step in r["explain"]:
            order.append(step["table"])
        r["join_order"] = order
        results.append(r)
    return {"results": results}


def e10_self_join(cursor):
    """Q8 delay propagation: self-join vs LAG, with and without INDEX(tail_number, sched_dep)."""
    sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
    import queries
    self_join = queries.QUERIES["Q8"]["sql"].replace("FROM flight a", "FROM flight_lab a") \
        .replace("JOIN flight d", "JOIN flight_lab d").replace("SELECT 1 FROM flight x", "SELECT 1 FROM flight_lab x")
    window = queries.QUERIES["Q8_window"]["sql"].replace("FROM flight\n", "FROM flight_lab\n")
    params = {"start_date": "2024-01-01", "end_date": "2024-01-31"}
    designs = [
        ("no index", []),
        ("INDEX(tail_number)", ["CREATE INDEX ix_tail ON flight_lab (tail_number)"]),
        ("INDEX(tail_number, sched_dep)", ["CREATE INDEX ix_tail_dep ON flight_lab (tail_number, sched_dep)"]),
    ]
    results = []
    for design_name, statements in designs:
        print(f"  design: {design_name}")
        apply_design(cursor, statements)
        for label, sql in [("self-join + NOT EXISTS", self_join), ("LAG window function", window)]:
            r = measure(cursor, f"{design_name} | {label} | Jan 2024", sql, params, warm_runs=3)
            r["design"] = design_name
            r["query"] = label
            results.append(r)
    return {"results": results}


def e11_point_lookup(cursor):
    """Q10: point lookup on the UNIQUE natural key vs. a full scan."""
    apply_design(cursor, [])
    cursor.execute("SELECT flight_date, carrier_code, flight_number, origin_code FROM flight "
                   "WHERE origin_code = 'BUR' AND arr_delay_min > 60 ORDER BY flight_id LIMIT 1")
    row = cursor.fetchone()
    params = {"flight_date": str(row[0]), "carrier": row[1], "flight_number": row[2], "origin": row[3]}
    sql = """
SELECT * FROM {table} f
WHERE f.flight_date = %(flight_date)s AND f.carrier_code = %(carrier)s
  AND f.flight_number = %(flight_number)s AND f.origin_code = %(origin)s"""
    results = []
    r = measure(cursor, "flight_lab (no secondary index)", sql.format(table="flight_lab"), params)
    r["design"] = "no index"
    results.append(r)
    r = measure(cursor, "flight (UNIQUE natural key)", sql.format(table="flight"), params)
    r["design"] = "UNIQUE(flight_date, carrier_code, flight_number, origin_code)"
    results.append(r)
    return {"results": results, "lookup": params}


def e12_btree(cursor):
    """B+ tree sizes and heights from InnoDB's own statistics, vs. a hand estimate."""
    cursor.execute("""
        SELECT table_name, index_name, stat_name, stat_value
        FROM mysql.innodb_index_stats
        WHERE database_name = DATABASE() AND table_name IN ('flight', 'weather_hour', 'delay_cause')
          AND stat_name IN ('size', 'n_leaf_pages')""")
    stats = {}
    for table_name, index_name, stat_name, value in cursor.fetchall():
        key = f"{table_name}.{index_name}"
        if key not in stats:
            stats[key] = {}
        stats[key][stat_name] = int(value)
    cursor.execute("SELECT table_name, table_rows, avg_row_length, data_length, index_length "
                   "FROM information_schema.tables WHERE table_schema = DATABASE() "
                   "AND table_name IN ('flight', 'weather_hour', 'delay_cause')")
    tables = []
    for row in cursor.fetchall():
        tables.append({"table": row[0], "rows_estimate": row[1], "avg_row_length": row[2],
                       "data_mb": round(row[3] / 1048576, 1), "index_mb": round(row[4] / 1048576, 1)})
    return {"index_stats": stats, "tables": tables}


def e13_write_cost(cursor):
    """The price of indexes: insert the same 200,000 flights into a copy with only a
    primary key and into a copy with all of flight's final indexes."""
    columns = ("flight_id, flight_date, carrier_code, flight_number, tail_number, origin_code, dest_code, "
               "sched_dep, sched_arr, dep_delay_min, arr_delay_min, taxi_out_min, taxi_in_min, "
               "air_time_min, distance_mi, cancelled, cancellation_code, diverted")
    results = []
    for name, template in [("write_pk_only", "flight_lab"), ("write_all_indexes", "flight")]:
        timings = []
        for run in range(3):
            cursor.execute(f"DROP TABLE IF EXISTS {name}")
            # CREATE TABLE ... LIKE copies the columns and indexes (not the foreign keys)
            cursor.execute(f"CREATE TABLE {name} LIKE {template}")
            if template == "flight_lab":
                drop_secondary_indexes(cursor, name)
            start = time.perf_counter()
            cursor.execute(f"INSERT INTO {name} ({columns}) SELECT {columns} FROM flight WHERE flight_id <= 200000")
            timings.append(time.perf_counter() - start)
        cursor.execute("SELECT COUNT(DISTINCT index_name) FROM information_schema.statistics "
                       "WHERE table_schema = DATABASE() AND table_name = %s", (name,))
        index_count = cursor.fetchone()[0]
        cursor.execute(f"ANALYZE TABLE {name}")
        cursor.fetchall()
        cursor.execute("SELECT data_length, index_length FROM information_schema.tables "
                       "WHERE table_schema = DATABASE() AND table_name = %s", (name,))
        sizes = cursor.fetchone()
        results.append({"label": name, "indexes": index_count, "runs_s": timings,
                        "median_s": statistics.median(timings),
                        "data_mb": round(sizes[0] / 1048576, 1), "index_mb": round(sizes[1] / 1048576, 1)})
        print(f"    {name}: {index_count} indexes, median {statistics.median(timings):.2f}s")
        cursor.execute(f"DROP TABLE {name}")
    return {"write_results": results}


def e14_groupby_workload(cursor):
    """GROUP BY on the real workload queries Q1, Q3 and Q7 (as the proposal planned):
    temporary table vs. index access / index order, under three designs each."""
    import queries
    # Run each workload query against flight_lab instead of flight
    q1 = queries.QUERIES["Q1"]
    q3 = queries.QUERIES["Q3"]
    q7 = queries.QUERIES["Q7"]
    cases = [
        ("Q1 (GROUP BY origin, month expression)", q1["sql"].replace("FROM flight f", "FROM flight_lab f"), q1["params"],
         "CREATE INDEX ix_cover ON flight_lab (origin_code, flight_date, cancelled, dep_delay_min, carrier_code)"),
        ("Q3 (GROUP BY origin, HOUR(sched_dep))", q3["sql"].replace("FROM flight f", "FROM flight_lab f"), q3["params"],
         "CREATE INDEX ix_cover ON flight_lab (origin_code, flight_date, cancelled, sched_dep, dep_delay_min, carrier_code)"),
        ("Q7 (GROUP BY origin, YEAR(flight_date), cause)", q7["sql"].replace("FROM flight f", "FROM flight_lab f"), q7["params"],
         "CREATE INDEX ix_cover ON flight_lab (cancelled, origin_code, flight_date, cancellation_code)"),
    ]
    results = []
    for label, sql, params, cover_index in cases:
        designs = [
            ("no index", []),
            ("INDEX(origin_code, flight_date)", ["CREATE INDEX ix_origin_date ON flight_lab (origin_code, flight_date)"]),
            ("covering index", [cover_index]),
        ]
        for design_name, statements in designs:
            print(f"  {label} | {design_name}")
            apply_design(cursor, statements)
            r = measure(cursor, f"{label} | {design_name}", sql, params)
            r["design"] = design_name
            r["query"] = label
            results.append(r)

    # Q7 grouped on plain columns (no YEAR()), so an index can supply the group order
    q7_plain = """
SELECT f.origin_code, f.cancellation_code, COUNT(*) AS cancellations
FROM flight_lab f
WHERE f.cancelled = 1 AND f.origin_code IN ('LAX','BUR','LGB','SNA','ONT')
GROUP BY f.origin_code, f.cancellation_code"""
    for design_name, statements in [("no index", []),
                                    ("INDEX(cancelled, origin_code, cancellation_code)",
                                     ["CREATE INDEX ix_cancel ON flight_lab (cancelled, origin_code, cancellation_code)"])]:
        print(f"  Q7 by origin + cause only | {design_name}")
        apply_design(cursor, statements)
        r = measure(cursor, f"Q7 by origin + cause only | {design_name}", q7_plain, {})
        r["design"] = design_name
        r["query"] = "Q7 by origin + cause only"
        results.append(r)
    return {"results": results}


EXPERIMENTS = {
    "E1": ("Selectivity and composite-index column order (Q1/Q4)", e1_selectivity),
    "E2": ("Histogram statistics on origin_code", e2_histogram),
    "E3": ("Covering index for Q2", e3_covering),
    "E4": ("ORDER BY ... LIMIT: filesort vs. index order (Q4)", e4_order_by),
    "E5": ("External merge sort and sort_buffer_size", e5_external_sort),
    "E6": ("GROUP BY: temporary table vs. index order", e6_group_by),
    "E7": ("Join algorithms: index nested-loop vs. hash join (Q5)", e7_join_algorithms),
    "E8": ("Sargable join keys and the generated column sched_dep_hour", e8_sargable),
    "E9": ("Join order and predicate selectivity (Q6/Q9)", e9_join_order),
    "E10": ("Self-join vs. window function (Q8)", e10_self_join),
    "E11": ("Point lookup (Q10)", e11_point_lookup),
    "E12": ("B+ tree size and height", e12_btree),
    "E13": ("Write cost of the final indexes", e13_write_cost),
    "E14": ("GROUP BY on workload queries Q1, Q3, Q7", e14_groupby_workload),
}


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    wanted = sys.argv[1:]
    if len(wanted) == 0:
        wanted = list(EXPERIMENTS.keys())

    json_path = os.path.join(RESULTS_DIR, "results.json")
    all_results = {}
    if os.path.exists(json_path):
        with open(json_path) as f:
            all_results = json.load(f)

    conn = config.connect()
    conn.autocommit = True
    cursor = conn.cursor(buffered=True)
    cursor.execute(f"SET SESSION max_execution_time = {TIMEOUT_MS}")
    setup_lab_tables(cursor)

    for key in wanted:
        title, function = EXPERIMENTS[key]
        print(f"{key}: {title}", flush=True)
        start = time.time()
        output = function(cursor)
        output["title"] = title
        output["minutes"] = round((time.time() - start) / 60, 1)
        all_results[key] = output
        # Save after every experiment so a crash never loses finished work
        with open(json_path, "w") as f:
            json.dump(all_results, f, indent=1, default=str)

    drop_secondary_indexes(cursor, "flight_lab")
    conn.close()
    print("Saved", json_path)


if __name__ == "__main__":
    main()

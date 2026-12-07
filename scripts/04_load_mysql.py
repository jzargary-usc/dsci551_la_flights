"""
Step 4: Create the schema and bulk-load every cleaned CSV into MySQL.

Why it is done this way:
- schema.sql drops and recreates the database, so the whole load is repeatable from scratch.
- Parent tables are loaded BEFORE child tables (airport, carrier, ... then flight, then
  delay_cause). Foreign-key checks stay ON the whole time, so if any row pointed at a
  missing parent, MySQL would reject it. A clean load is proof the data is consistent.
- Rows are inserted in batches of 5,000 with executemany, which sends one multi-row
  INSERT per batch instead of 1.7 million single-row round trips.
- At the end we run ANALYZE TABLE so the optimizer has fresh statistics, then print
  row counts and a few integrity checks.
"""
import csv
import os
import time

import config

HERE = os.path.dirname(__file__)
CLEAN = os.path.join(HERE, "..", "data", "clean")
SCHEMA = os.path.join(HERE, "..", "sql", "schema.sql")
INDEXES = os.path.join(HERE, "..", "sql", "indexes.sql")
BATCH_SIZE = 5000

# (table name, column list) in parent-before-child order
LOAD_ORDER = [
    ("airport", ["airport_code", "airport_name", "city", "state", "latitude", "longitude", "elevation_ft", "is_la_airport"]),
    ("carrier", ["carrier_code", "carrier_name"]),
    ("aircraft_model", ["model_code", "manufacturer", "model", "num_engines", "num_seats"]),
    ("aircraft", ["tail_number", "model_code", "year_mfr"]),
    ("cancellation_reason", ["code", "description"]),
    ("flight", ["flight_id", "flight_date", "carrier_code", "flight_number", "tail_number", "origin_code",
                "dest_code", "sched_dep", "sched_arr", "dep_delay_min", "arr_delay_min", "taxi_out_min",
                "taxi_in_min", "air_time_min", "distance_mi", "cancelled", "cancellation_code", "diverted"]),
    ("delay_cause", ["flight_id", "carrier_min", "weather_min", "nas_min", "security_min", "late_aircraft_min"]),
    ("weather_hour", ["airport_code", "obs_time", "temperature_c", "precip_mm", "rain_mm", "weather_code",
                      "cloud_cover_pct", "wind_speed_kmh", "wind_gust_kmh", "humidity_pct"]),
]


def run_sql_file(path, database=None):
    # Connect without a database for schema.sql, because that file creates it
    conn = config.connect(database=database)
    cursor = conn.cursor(buffered=True)
    with open(path) as f:
        sql_text = f.read()
    # Remove comment lines, then split on ";" to get one statement at a time
    lines = []
    for line in sql_text.splitlines():
        if not line.strip().startswith("--"):
            lines.append(line)
    statements = "\n".join(lines).split(";")
    for statement in statements:
        if statement.strip() != "":
            cursor.execute(statement)
            if cursor.with_rows:
                cursor.fetchall()
    conn.commit()
    conn.close()
    print(f"Ran {os.path.basename(path)}")


def load_table(conn, table, columns):
    cursor = conn.cursor()
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    path = os.path.join(CLEAN, f"{table}.csv")
    start = time.time()
    batch = []
    total = 0
    with open(path, newline="") as f:
        for row in csv.reader(f):
            # \N in the CSV means NULL; Python's None becomes SQL NULL
            values = []
            for value in row:
                if value == "\\N":
                    values.append(None)
                else:
                    values.append(value)
            batch.append(values)
            if len(batch) == BATCH_SIZE:
                cursor.executemany(sql, batch)
                total = total + len(batch)
                batch = []
        if len(batch) > 0:
            cursor.executemany(sql, batch)
            total = total + len(batch)
    conn.commit()
    print(f"  {table}: {total:,} rows in {time.time() - start:.1f}s")


def main():
    run_sql_file(SCHEMA)
    conn = config.connect()
    for table, columns in LOAD_ORDER:
        load_table(conn, table, columns)
    conn.close()

    # Build the final indexes once, AFTER the bulk load (see sql/indexes.sql)
    start = time.time()
    run_sql_file(INDEXES, database=config.MYSQL_DATABASE)
    print(f"  indexes built in {time.time() - start:.1f}s")
    conn = config.connect()

    cursor = conn.cursor()
    print("Refreshing optimizer statistics (ANALYZE TABLE)...")
    for table, columns in LOAD_ORDER:
        cursor.execute(f"ANALYZE TABLE {table}")
        cursor.fetchall()

    print("Integrity checks:")
    checks = [
        ("flights", "SELECT COUNT(*) FROM flight"),
        ("delay_cause rows", "SELECT COUNT(*) FROM delay_cause"),
        ("weather rows", "SELECT COUNT(*) FROM weather_hour"),
        ("flights touching no LA airport (should be 0)",
         "SELECT COUNT(*) FROM flight WHERE origin_code NOT IN ('LAX','BUR','LGB','SNA','ONT') "
         "AND dest_code NOT IN ('LAX','BUR','LGB','SNA','ONT')"),
        ("cancelled flights without a code (should be 0)",
         "SELECT COUNT(*) FROM flight WHERE cancelled = 1 AND cancellation_code IS NULL"),
        ("LA departures with no matching weather hour (should be 0)",
         "SELECT COUNT(*) FROM flight f LEFT JOIN weather_hour w ON w.airport_code = f.origin_code "
         "AND w.obs_time = DATE_FORMAT(f.sched_dep, '%Y-%m-%d %H:00:00') "
         "WHERE f.origin_code IN ('LAX','BUR','LGB','SNA','ONT') AND w.airport_code IS NULL"),
    ]
    for label, sql in checks:
        cursor.execute(sql)
        print(f"  {label}: {cursor.fetchone()[0]:,}")
    conn.close()


if __name__ == "__main__":
    main()

"""
Streamlit front end for the LA Flights & Weather database.

Nothing is hard-coded: every table and chart comes from a live query against MySQL
(or Firebase on the NoSQL page). The SQL lives in scripts/queries.py.

Run from the project folder:
    .venv/bin/streamlit run app/app.py
"""
import datetime
import json
import os
import sys

import pandas as pd
import requests
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import config    # noqa: E402
import queries   # noqa: E402

LA_AIRPORTS = ["LAX", "BUR", "LGB", "SNA", "ONT"]
MIN_DATE = datetime.date(2023, 1, 1)
MAX_DATE = datetime.date(2025, 12, 31)
RESULTS_JSON = os.path.join(HERE, "..", "experiments", "results", "results.json")

st.set_page_config(page_title="LA Flights & Weather", layout="wide")


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def run_query(sql, params):
    # A fresh connection per query keeps things simple and safe with Streamlit reruns
    conn = config.connect()
    cursor = conn.cursor()
    # Safety net for the demo: stop any SELECT that runs longer than 60 seconds
    cursor.execute("SET SESSION max_execution_time = 60000")
    try:
        cursor.execute(sql, params)
    except Exception as error:
        conn.close()
        st.error(f"Query stopped: {error}. Try a shorter date range.")
        st.stop()
    columns = cursor.column_names
    rows = cursor.fetchall()
    conn.close()
    frame = pd.DataFrame(rows, columns=columns)
    # MySQL DECIMAL values arrive as Python Decimal; convert so charts can plot them
    for column in frame.columns:
        if len(frame) > 0 and type(frame[column].iloc[0]).__name__ == "Decimal":
            frame[column] = frame[column].astype(float)
    return frame


def explain_analyze(sql, params):
    conn = config.connect()
    cursor = conn.cursor()
    cursor.execute("EXPLAIN ANALYZE " + sql, params)
    text = ""
    for row in cursor.fetchall():
        text = text + row[0]
    cursor.execute("EXPLAIN " + sql, params)
    columns = cursor.column_names
    table = pd.DataFrame(cursor.fetchall(), columns=columns)
    conn.close()
    return text, table


@st.cache_data
def load_choices():
    carriers = run_query("SELECT carrier_code, carrier_name FROM carrier ORDER BY carrier_name", {})
    airports = run_query("SELECT airport_code, airport_name FROM airport ORDER BY airport_code", {})
    return carriers, airports


# ---------------------------------------------------------------------------
# Charts for each workload query
# ---------------------------------------------------------------------------

def draw_chart(key, frame):
    if len(frame) == 0:
        return
    if key == "Q1":
        st.line_chart(frame.pivot(index="month", columns="airport", values="on_time_pct"))
    elif key == "Q2":
        st.bar_chart(frame.set_index("carrier_name")["on_time_arrival_pct"])
    elif key == "Q3":
        st.line_chart(frame.pivot(index="dep_hour", columns="airport", values="avg_dep_delay_min"))
        worst = frame[frame["rank_worst"] == 1]
        st.write("Worst hour at each airport:")
        st.dataframe(worst, hide_index=True)
    elif key == "Q5":
        st.bar_chart(frame.set_index("weather_condition")[["delayed_15_pct", "cancelled_pct"]])
    elif key == "Q6":
        st.bar_chart(frame.set_index("airport")["benign_pct"])
    elif key == "Q7":
        frame = frame.copy()
        frame["airport_year"] = frame["airport"] + " " + frame["year"].astype(str)
        st.bar_chart(frame.pivot(index="airport_year", columns="cause", values="cancellations"))
    elif key in ("Q8", "Q8_window"):
        st.bar_chart(frame.set_index("inbound_arrival")["avg_next_dep_delay_min"])
    elif key == "Q9":
        top = frame.head(15).copy()
        top["aircraft_model"] = top["manufacturer"] + " " + top["model"]
        st.bar_chart(top.set_index("aircraft_model")["avg_dep_delay_min"])
    elif key == "Q9_age":
        st.bar_chart(frame.set_index("aircraft_age")["avg_dep_delay_min"])
    elif key == "Q11":
        st.bar_chart(frame.set_index("dest_code")["cancel_pct"])


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_workload():
    st.header("Query workload (Q1 - Q11)")
    carriers, airports = load_choices()

    # The dropdown shows "Q1: title"; we map the chosen label back to its key
    label_to_key = {}
    for key in queries.QUERIES:
        if key != "Q10":     # Q10 has its own page
            label_to_key[f"{key}: {queries.QUERIES[key]['title']}"] = key
    chosen_label = st.selectbox("Query", list(label_to_key.keys()))
    key = label_to_key[chosen_label]
    q = queries.QUERIES[key]
    st.info(q["question"])

    # Build the input widgets from the parameters this query actually uses
    params = dict(q["params"])
    columns = st.columns(4)
    if "start_date" in params:
        default_start = datetime.date.fromisoformat(params["start_date"])
        default_end = datetime.date.fromisoformat(params["end_date"])
        picked = columns[0].date_input("Date range", (default_start, default_end),
                                       min_value=MIN_DATE, max_value=MAX_DATE)
        if len(picked) == 2:
            params["start_date"] = picked[0].isoformat()
            params["end_date"] = picked[1].isoformat()
    if "airport" in params:
        params["airport"] = columns[1].selectbox("Airport", LA_AIRPORTS, index=LA_AIRPORTS.index(params["airport"]))
    if "origin" in params:
        params["origin"] = columns[1].selectbox("Origin", LA_AIRPORTS, index=LA_AIRPORTS.index(params["origin"]))
        dest_codes = list(airports["airport_code"])
        params["dest"] = columns[2].selectbox("Destination", dest_codes, index=dest_codes.index(params["dest"]))
    if "carrier" in params:
        name_to_code = {"All airlines": "ALL"}
        for i in range(len(carriers)):
            name_to_code[carriers["carrier_name"].iloc[i]] = carriers["carrier_code"].iloc[i]
        chosen_name = columns[3].selectbox("Airline", list(name_to_code.keys()))
        params["carrier"] = name_to_code[chosen_name]
    if "min_flights" in params:
        params["min_flights"] = columns[2].number_input("Minimum flights per group", 1, 100000, params["min_flights"])

    run_col, plan_col = st.columns([1, 1])
    if run_col.button("Run query", type="primary"):
        st.session_state["last_run"] = (key, params)
    if plan_col.button("Show plan (EXPLAIN ANALYZE)"):
        st.session_state["last_plan"] = (key, params)

    last_run = st.session_state.get("last_run")
    if last_run is not None and last_run[0] == key:
        start = datetime.datetime.now()
        frame = run_query(q["sql"], last_run[1])
        elapsed = (datetime.datetime.now() - start).total_seconds()
        st.caption(f"{len(frame)} rows in {elapsed:.2f} s")
        draw_chart(key, frame)
        st.dataframe(frame, hide_index=True, width="stretch")

    last_plan = st.session_state.get("last_plan")
    if last_plan is not None and last_plan[0] == key:
        text, table = explain_analyze(q["sql"], last_plan[1])
        st.subheader("EXPLAIN")
        st.dataframe(table, hide_index=True, width="stretch")
        st.subheader("EXPLAIN ANALYZE")
        st.code(text, language="text")

    with st.expander("SQL"):
        st.code(queries.render_sql(q["sql"], params), language="sql")


def page_lookup():
    st.header("Flight lookup (Q10)")
    st.write("Pick a date and an LA airport, then a flight, to see its status, delay causes and weather.")
    columns = st.columns(3)
    day = columns[0].date_input("Date", datetime.date(2024, 2, 4), min_value=MIN_DATE, max_value=MAX_DATE)
    airport = columns[1].selectbox("Departing from", LA_AIRPORTS)
    # This list query uses INDEX(origin_code, flight_date)
    flights = run_query("""
        SELECT carrier_code, flight_number, dest_code, LEFT(TIME(sched_dep), 5) AS dep_time
        FROM flight WHERE origin_code = %(origin)s AND flight_date = %(day)s
        ORDER BY sched_dep""", {"origin": airport, "day": day.isoformat()})
    if len(flights) == 0:
        st.warning("No flights found.")
        return
    options = []
    for i in range(len(flights)):
        row = flights.iloc[i]
        options.append(f"{row['carrier_code']} {row['flight_number']} to {row['dest_code']} at {row['dep_time']}")
    chosen_option = columns[2].selectbox(f"Flight ({len(options)} that day)", options)
    chosen = flights.iloc[options.index(chosen_option)]
    params = {"flight_date": day.isoformat(), "carrier": chosen["carrier_code"],
              "flight_number": int(chosen["flight_number"]), "origin": airport}

    frame = run_query(queries.QUERIES["Q10"]["sql"], params)
    if len(frame) == 0:
        st.warning("Flight not found.")
        return
    flight = frame.iloc[0]
    status = "Cancelled" if flight["cancelled"] else ("Diverted" if flight["diverted"] else "Operated")
    metric_cols = st.columns(4)
    metric_cols[0].metric("Status", status)
    metric_cols[1].metric("Departure delay (min)", flight["dep_delay_min"])
    metric_cols[2].metric("Arrival delay (min)", flight["arr_delay_min"])
    metric_cols[3].metric("Weather at departure", f"{flight['dep_precip_mm']} mm rain, gusts {flight['dep_gust_kmh']} km/h")
    st.dataframe(frame.T.rename(columns={0: "value"}).astype(str), width="stretch")

    if st.button("Show plan (EXPLAIN ANALYZE)"):
        text, table = explain_analyze(queries.QUERIES["Q10"]["sql"], params)
        st.dataframe(table, hide_index=True, width="stretch")
        st.code(text, language="text")


def page_experiments():
    st.header("Physical-design experiments")
    if not os.path.exists(RESULTS_JSON):
        st.warning("Run experiments/run_experiments.py first.")
        return
    with open(RESULTS_JSON) as f:
        results = json.load(f)
    label_to_key = {}
    for key in results:
        label_to_key[f"{key}: {results[key].get('title', '')}"] = key
    chosen_label = st.selectbox("Experiment", list(label_to_key.keys()))
    experiment = results[label_to_key[chosen_label]]
    if "results" not in experiment:
        st.json(experiment)
        return
    rows = []
    for r in experiment["results"]:
        plan_steps = []
        for step in r["explain"]:
            plan_steps.append(f"{step.get('table')}: {step.get('type')} / key={step.get('key')} / rows={step.get('rows')}")
        extra = []
        for step in r["explain"]:
            if step.get("Extra"):
                extra.append(step["Extra"])
        rows.append({
            "case": r["label"],
            "plan": " -> ".join(plan_steps),
            "Extra": " | ".join(extra),
            "first run (s)": r["first_run_s"],
            "warm median (s)": r["warm_median_s"],
            "rows read (Handler_read_next + rnd_next)":
                r["counters"].get("Handler_read_next", 0) + r["counters"].get("Handler_read_rnd_next", 0),
            "Sort_merge_passes": r["counters"].get("Sort_merge_passes"),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    for r in experiment["results"]:
        with st.expander(f"EXPLAIN ANALYZE: {r['label']}"):
            st.code(r["explain_analyze"], language="text")


def page_database():
    st.header("Database overview")
    st.write("Eight tables in MySQL database `la_flights`. `flight` is the fact table; every arrow "
             "below is a FOREIGN KEY. Weather is matched to flights at query time on (airport, scheduled hour).")
    st.code("""airport  <-- origin_code / dest_code --  flight  -- carrier_code -->  carrier
                                         |   \\-- tail_number --> aircraft -- model_code --> aircraft_model
                                         |   \\-- cancellation_code --> cancellation_reason
          delay_cause (flight_id PK+FK, 1 : 0..1)
          weather_hour (airport_code, obs_time)  ~ joined on origin_code + scheduled hour""", language="text")

    # Sizes come from information_schema, so they are always current
    sizes = run_query("""
        SELECT table_name AS table_name, table_rows AS approx_rows,
               ROUND(data_length / 1048576, 1) AS data_mb,
               ROUND(index_length / 1048576, 1) AS index_mb
        FROM information_schema.tables
        WHERE table_schema = DATABASE() AND table_name NOT LIKE '%%_lab'
        ORDER BY data_length DESC""", {})
    counts = []
    for name in sizes["table_name"]:
        counts.append(int(run_query(f"SELECT COUNT(*) AS n FROM `{name}`", {})["n"].iloc[0]))
    sizes["exact_rows"] = counts
    metric_cols = st.columns(3)
    metric_cols[0].metric("Flights", f"{sizes[sizes['table_name'] == 'flight']['exact_rows'].iloc[0]:,}")
    metric_cols[1].metric("Weather hours", f"{sizes[sizes['table_name'] == 'weather_hour']['exact_rows'].iloc[0]:,}")
    metric_cols[2].metric("Total size (data + indexes)", f"{sizes['data_mb'].sum() + sizes['index_mb'].sum():.0f} MB")
    st.dataframe(sizes, hide_index=True, width="stretch")

    table = st.selectbox("Show a table's definition and sample rows", list(sizes["table_name"]))
    conn = config.connect()
    cursor = conn.cursor()
    cursor.execute(f"SHOW CREATE TABLE `{table}`")
    create_sql = cursor.fetchone()[1]
    conn.close()
    st.code(create_sql, language="sql")
    st.dataframe(run_query(f"SELECT * FROM `{table}` LIMIT 10", {}), hide_index=True, width="stretch")


# Live before/after experiments for the demo. They run on flight_lab, the copy of
# flight that has only a primary key, so "before" really means "no index".
LIVE_EXPERIMENTS = {
    "Q4: top-20 most-delayed (filesort vs. index-provided order)": {
        "sql": """SELECT f.flight_date, f.carrier_code, f.flight_number, f.dest_code, f.arr_delay_min
FROM flight_lab f
WHERE f.origin_code = %(airport)s AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'
ORDER BY f.arr_delay_min DESC
LIMIT 20""",
        "index": "CREATE INDEX ix_live ON flight_lab (origin_code, arr_delay_min)",
    },
    "Q1: one airport, one year (selectivity: try LGB vs. LAX)": {
        "sql": """SELECT COUNT(*) AS departures, AVG(f.dep_delay_min < 15) AS on_time_rate
FROM flight_lab f
WHERE f.origin_code = %(airport)s AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'""",
        "index": "CREATE INDEX ix_live ON flight_lab (origin_code, flight_date)",
    },
    "Q1: same query with single-column INDEX(origin_code)": {
        "sql": """SELECT COUNT(*) AS departures, AVG(f.dep_delay_min < 15) AS on_time_rate
FROM flight_lab f
WHERE f.origin_code = %(airport)s AND f.flight_date BETWEEN '2024-01-01' AND '2024-12-31'""",
        "index": "CREATE INDEX ix_live ON flight_lab (origin_code)",
    },
    "Q2: route reliability (covering index)": {
        "sql": """SELECT f.carrier_code, COUNT(*) AS flights, AVG(f.arr_delay_min < 15) AS on_time_rate
FROM flight_lab f
WHERE f.origin_code = %(airport)s AND f.dest_code = 'SFO' AND f.arr_delay_min IS NOT NULL
GROUP BY f.carrier_code""",
        "index": "CREATE INDEX ix_live ON flight_lab (origin_code, dest_code, carrier_code, arr_delay_min)",
    },
}


def run_live_design(sql, params, index_sql):
    conn = config.connect()
    conn.autocommit = True
    cursor = conn.cursor(buffered=True)
    # Start from a table with no secondary indexes, then add the one being tested
    cursor.execute("SELECT DISTINCT index_name FROM information_schema.statistics "
                   "WHERE table_schema = DATABASE() AND table_name = 'flight_lab' AND index_name <> 'PRIMARY'")
    for row in cursor.fetchall():
        cursor.execute(f"DROP INDEX `{row[0]}` ON flight_lab")
    if index_sql is not None:
        cursor.execute(index_sql)
        cursor.execute("ANALYZE TABLE flight_lab")
    cursor.execute("EXPLAIN " + sql, params)
    columns = cursor.column_names
    plan = pd.DataFrame(cursor.fetchall(), columns=columns)
    timings = []
    for i in range(3):
        start = datetime.datetime.now()
        cursor.execute(sql, params)
        cursor.fetchall()
        timings.append((datetime.datetime.now() - start).total_seconds())
    timings.sort()
    cursor.execute("EXPLAIN ANALYZE " + sql, params)
    analyze_text = ""
    for row in cursor.fetchall():
        analyze_text = analyze_text + row[0]
    conn.close()
    return {"plan": plan, "median_s": timings[1], "analyze": analyze_text}


def page_live_experiment():
    st.header("Live physical-design experiment")
    st.write("Runs on `flight_lab`, a copy of `flight` with only a primary key (no foreign-key indexes), "
             "so BEFORE truly has no secondary index. AFTER adds one index and reruns the same query.")
    exists = run_query("SELECT COUNT(*) AS n FROM information_schema.tables "
                       "WHERE table_schema = DATABASE() AND table_name = 'flight_lab'", {})
    if exists["n"].iloc[0] == 0:
        st.warning("flight_lab does not exist yet. Run: python experiments/run_experiments.py")
        return
    name = st.selectbox("Experiment", list(LIVE_EXPERIMENTS.keys()))
    airport = st.selectbox("Airport", LA_AIRPORTS, index=2)
    experiment = LIVE_EXPERIMENTS[name]
    params = {"airport": airport}
    st.code(queries.render_sql(experiment["sql"], params), language="sql")
    st.caption("AFTER adds: " + experiment["index"])

    if st.button("Run BEFORE and AFTER", type="primary"):
        with st.spinner("Running without the index, then building it and running again..."):
            before = run_live_design(experiment["sql"], params, None)
            after = run_live_design(experiment["sql"], params, experiment["index"])
        st.session_state["live"] = (name, airport, before, after)

    live = st.session_state.get("live")
    if live is not None and live[0] == name and live[1] == airport:
        before = live[2]
        after = live[3]
        columns = st.columns(2)
        columns[0].subheader(f"BEFORE: {before['median_s'] * 1000:.1f} ms")
        columns[0].dataframe(before["plan"], hide_index=True)
        columns[0].code(before["analyze"], language="text")
        columns[1].subheader(f"AFTER: {after['median_s'] * 1000:.1f} ms")
        columns[1].dataframe(after["plan"], hide_index=True)
        columns[1].code(after["analyze"], language="text")


def page_firebase():
    st.header("NoSQL: Firebase Realtime Database")
    base = config.FIREBASE_URL.rstrip("/")
    st.caption(f"Live REST calls to {base}")
    airport = st.selectbox("Airport", LA_AIRPORTS)
    columns = st.columns(2)
    start = columns[0].date_input("From", datetime.date(2024, 2, 1), min_value=MIN_DATE, max_value=MAX_DATE)
    end = columns[1].date_input("To", datetime.date(2024, 2, 14), min_value=MIN_DATE, max_value=MAX_DATE)

    if st.button("Daily summaries in date range (orderBy=$key)"):
        url = f'{base}/daily_summary/{airport}.json'
        params = {"orderBy": '"$key"', "startAt": f'"{start.isoformat()}"', "endAt": f'"{end.isoformat()}"'}
        st.code(f'GET /daily_summary/{airport}.json?orderBy="$key"&startAt="{start}"&endAt="{end}"')
        data = requests.get(url, params=params, timeout=60).json()
        frame = pd.DataFrame.from_dict(data, orient="index").sort_index()
        st.line_chart(frame[["on_time_pct"]])
        st.dataframe(frame, width="stretch")

    if st.button("10 worst days (orderBy=on_time_pct, limitToFirst=10)"):
        url = f'{base}/daily_summary/{airport}.json'
        params = {"orderBy": '"on_time_pct"', "limitToFirst": 10}
        st.code(f'GET /daily_summary/{airport}.json?orderBy="on_time_pct"&limitToFirst=10')
        data = requests.get(url, params=params, timeout=60).json()
        # The JSON object has no order, so sort again in Python
        frame = pd.DataFrame.from_dict(data, orient="index").sort_values("on_time_pct")
        st.dataframe(frame, width="stretch")

    sample_day = st.date_input("Sample-month day (Feb 2024)", datetime.date(2024, 2, 4),
                               min_value=datetime.date(2024, 2, 1), max_value=datetime.date(2024, 2, 29))
    if st.button("Flights delayed 60+ min that day (orderBy=dep_delay_min, startAt=60)"):
        url = f"{base}/flights/{sample_day.isoformat()}.json"
        st.code(f'GET /flights/{sample_day}.json?orderBy="dep_delay_min"&startAt=60')
        data = requests.get(url, params={"orderBy": '"dep_delay_min"', "startAt": 60}, timeout=60).json()
        records = []
        for key in data:
            flight = data[key]
            weather = flight.get("departure_weather", {})
            records.append({"flight": key, "origin": flight["origin"], "dest": flight["dest"],
                            "carrier": flight["carrier_name"], "dep_delay_min": flight["dep_delay_min"],
                            "precip_mm": weather.get("precip_mm"), "gust_kmh": weather.get("wind_gust_kmh")})
        frame = pd.DataFrame(records)
        if len(frame) > 0:
            frame = frame.sort_values("dep_delay_min", ascending=False)
        st.caption(f"{len(frame)} flights")
        st.dataframe(frame, hide_index=True, width="stretch")


PAGES = {
    "Database overview": page_database,
    "Workload queries": page_workload,
    "Flight lookup (Q10)": page_lookup,
    "Live index experiment": page_live_experiment,
    "Experiment results": page_experiments,
    "Firebase (NoSQL)": page_firebase,
}

st.sidebar.title("LA Flights & Weather")
st.sidebar.caption("DSCI 551 - LAX, BUR, LGB, SNA, ONT - 2023-2025")
page = st.sidebar.radio("Page", list(PAGES.keys()))
PAGES[page]()

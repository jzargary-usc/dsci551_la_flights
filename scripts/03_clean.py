"""
Step 3: Clean the raw files and write one tidy CSV per table into data/clean/.

What happens here (and why):
- BTS files are national (~600K rows/month, 109 columns). We read each one in chunks
  (so memory stays small) and keep only rows where Origin OR Dest is an LA airport.
- BTS times are "hhmm" strings like "0730". We turn them into real DATETIME values.
  "2400" means midnight at the END of the day, so it becomes 00:00 of the next day.
  If the scheduled arrival clock time is earlier than the departure clock time, the
  flight landed the next day (an overnight / red-eye flight).
- Empty strings become NULL (written as \\N, which MySQL understands as NULL).
- Delay-cause columns go to their own file, only for flights that have them.
- We assign flight_id ourselves (1, 2, 3, ...) so delay_cause.csv can point at it.
- Duplicate natural keys (date, carrier, flight number, origin) would break the UNIQUE
  constraint, so we keep the first and count how many we dropped.
- Reference tables are filtered to only the airports / carriers / tails used.
"""
import csv
import glob
import json
import os
import zipfile
from datetime import datetime, timedelta

import pandas as pd

HERE = os.path.dirname(__file__)
RAW = os.path.join(HERE, "..", "data", "raw")
CLEAN = os.path.join(HERE, "..", "data", "clean")
LA_AIRPORTS = ["LAX", "BUR", "LGB", "SNA", "ONT"]
NULL = "\\N"

BTS_COLUMNS = [
    "FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Tail_Number",
    "Origin", "Dest", "CRSDepTime", "CRSArrTime", "DepDelay", "ArrDelay",
    "TaxiOut", "TaxiIn", "AirTime", "Distance", "Cancelled", "CancellationCode",
    "Diverted", "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay",
    "LateAircraftDelay",
]


def to_int_or_null(value):
    # BTS stores numbers like "37.00"; empty cells come in as NaN (a float).
    if value is None or isinstance(value, float) or value == "":
        return NULL
    return str(int(float(value)))


def hhmm_to_datetime(flight_date, hhmm):
    # flight_date is a date object, hhmm is a string like "0730" or "2400"
    hhmm = hhmm.zfill(4)
    hours = int(hhmm[0:2])
    minutes = int(hhmm[2:4])
    start_of_day = datetime(flight_date.year, flight_date.month, flight_date.day)
    # Adding a timedelta handles "2400" correctly (it rolls into the next day)
    return start_of_day + timedelta(hours=hours, minutes=minutes)


def clean_flights():
    zip_paths = sorted(glob.glob(os.path.join(RAW, "bts", "bts_*.zip")))
    print(f"Found {len(zip_paths)} monthly BTS files")

    flight_out = open(os.path.join(CLEAN, "flight.csv"), "w", newline="")
    delay_out = open(os.path.join(CLEAN, "delay_cause.csv"), "w", newline="")
    flight_writer = csv.writer(flight_out)
    delay_writer = csv.writer(delay_out)

    seen_keys = set()        # natural keys already written, to drop duplicates
    used_airports = set()
    used_carriers = set()
    used_tails = set()
    next_id = 1
    duplicates = 0
    overnight = 0

    for zip_path in zip_paths:
        month_rows = 0
        with zipfile.ZipFile(zip_path) as z:
            csv_name = None
            for name in z.namelist():
                if name.endswith(".csv"):
                    csv_name = name
            reader = pd.read_csv(z.open(csv_name), usecols=BTS_COLUMNS, dtype=str, chunksize=200000)
            for chunk in reader:
                # Keep only flights that touch an LA airport
                is_la = chunk["Origin"].isin(LA_AIRPORTS) | chunk["Dest"].isin(LA_AIRPORTS)
                chunk = chunk[is_la]

                for row in chunk.itertuples(index=False):
                    key = (row.FlightDate, row.Reporting_Airline, row.Flight_Number_Reporting_Airline, row.Origin)
                    if key in seen_keys:
                        duplicates = duplicates + 1
                        continue
                    seen_keys.add(key)

                    flight_date = datetime.strptime(row.FlightDate, "%Y-%m-%d").date()
                    sched_dep = hhmm_to_datetime(flight_date, row.CRSDepTime)
                    sched_arr = hhmm_to_datetime(flight_date, row.CRSArrTime)
                    # Arrival clock time earlier than departure -> it landed the next day
                    if sched_arr < sched_dep:
                        sched_arr = sched_arr + timedelta(days=1)
                        overnight = overnight + 1

                    tail = row.Tail_Number
                    if isinstance(tail, float) or tail == "":
                        tail = NULL
                    else:
                        tail = tail.strip().upper()
                        used_tails.add(tail)

                    cancelled = int(float(row.Cancelled))
                    cancel_code = row.CancellationCode
                    if cancelled == 0 or isinstance(cancel_code, float):
                        cancel_code = NULL

                    flight_writer.writerow([
                        next_id, row.FlightDate, row.Reporting_Airline,
                        int(row.Flight_Number_Reporting_Airline), tail,
                        row.Origin, row.Dest,
                        sched_dep.strftime("%Y-%m-%d %H:%M:%S"),
                        sched_arr.strftime("%Y-%m-%d %H:%M:%S"),
                        to_int_or_null(row.DepDelay), to_int_or_null(row.ArrDelay),
                        to_int_or_null(row.TaxiOut), to_int_or_null(row.TaxiIn),
                        to_int_or_null(row.AirTime), to_int_or_null(row.Distance),
                        cancelled, cancel_code, int(float(row.Diverted)),
                    ])

                    # Delay causes exist only for flights that arrived 15+ min late
                    if not isinstance(row.CarrierDelay, float):
                        delay_writer.writerow([
                            next_id,
                            to_int_or_null(row.CarrierDelay), to_int_or_null(row.WeatherDelay),
                            to_int_or_null(row.NASDelay), to_int_or_null(row.SecurityDelay),
                            to_int_or_null(row.LateAircraftDelay),
                        ])

                    used_airports.add(row.Origin)
                    used_airports.add(row.Dest)
                    used_carriers.add(row.Reporting_Airline)
                    next_id = next_id + 1
                    month_rows = month_rows + 1
        print(f"{os.path.basename(zip_path)}: {month_rows} LA flights")

    flight_out.close()
    delay_out.close()
    print(f"Total flights: {next_id - 1}, duplicates dropped: {duplicates}, overnight arrivals: {overnight}")
    return used_airports, used_carriers, used_tails


def clean_airports(used_airports):
    path = os.path.join(RAW, "ref", "airports.csv")
    found = set()
    out = open(os.path.join(CLEAN, "airport.csv"), "w", newline="")
    writer = csv.writer(out)
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["iata_code"]
            # Some IATA codes are reused by tiny foreign strips; prefer the first real match
            if code in used_airports and code not in found:
                state = NULL
                if row["iso_region"].startswith("US-"):
                    state = row["iso_region"][3:5]
                elevation = row["elevation_ft"]
                if elevation == "":
                    elevation = NULL
                is_la = 1 if code in LA_AIRPORTS else 0
                writer.writerow([code, row["name"][:100], row["municipality"][:60] or NULL, state,
                                 round(float(row["latitude_deg"]), 5), round(float(row["longitude_deg"]), 5),
                                 elevation, is_la])
                found.add(code)
    out.close()

    # Second pass: OurAirports sometimes relabels an IATA code (for example Palm Beach,
    # PBI, is listed as "DJT"). For any code still missing, match the US ICAO ident
    # "K" + code instead (KPBI).
    out = open(os.path.join(CLEAN, "airport.csv"), "a", newline="")
    writer = csv.writer(out)
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ident"].startswith("K") and len(row["ident"]) == 4:
                code = row["ident"][1:]
                if code in used_airports and code not in found:
                    elevation = row["elevation_ft"]
                    if elevation == "":
                        elevation = NULL
                    writer.writerow([code, row["name"][:100], row["municipality"][:60] or NULL,
                                     row["iso_region"][3:5], round(float(row["latitude_deg"]), 5),
                                     round(float(row["longitude_deg"]), 5), elevation, 0])
                    found.add(code)
                    print(f"Airport {code} matched by ICAO ident {row['ident']}")
    out.close()

    # Any code BTS uses that OurAirports lacks still needs a row for the FK to hold
    missing = used_airports - found
    if len(missing) > 0:
        print("Airports missing from OurAirports (added with name only):", sorted(missing))
        out = open(os.path.join(CLEAN, "airport.csv"), "a", newline="")
        writer = csv.writer(out)
        for code in sorted(missing):
            writer.writerow([code, code, NULL, NULL, NULL, NULL, NULL, 0])
        out.close()
    print(f"Airports: {len(used_airports)}")


def clean_carriers(used_carriers):
    names = {}
    with open(os.path.join(RAW, "ref", "L_UNIQUE_CARRIERS.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            names[row["Code"]] = row["Description"]
    out = open(os.path.join(CLEAN, "carrier.csv"), "w", newline="")
    writer = csv.writer(out)
    for code in sorted(used_carriers):
        writer.writerow([code, names.get(code, code)])
    out.close()
    print(f"Carriers: {len(used_carriers)}")


def clean_aircraft(used_tails):
    # MASTER.txt: one row per registered aircraft. N-NUMBER has NO leading "N",
    # while most BTS tail numbers DO ("N110AN"). A few BTS tails already lack the N
    # ("192NV"). So we build the FAA-style key for each BTS tail by stripping a
    # leading "N" only when there is one.
    faa_key_to_tail = {}
    for tail in used_tails:
        if tail.startswith("N"):
            faa_key_to_tail[tail[1:]] = tail
        else:
            faa_key_to_tail[tail] = tail

    tail_info = {}
    with open(os.path.join(RAW, "ref", "MASTER.txt"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            faa_key = row["N-NUMBER"].strip()
            if faa_key in faa_key_to_tail:
                tail = faa_key_to_tail[faa_key]
                year = row["YEAR MFR"].strip()
                if year == "" or year == "0":
                    year = NULL
                tail_info[tail] = (row["MFR MDL CODE"].strip(), year)

    used_models = set()
    for tail in tail_info:
        used_models.add(tail_info[tail][0])

    model_out = open(os.path.join(CLEAN, "aircraft_model.csv"), "w", newline="")
    model_writer = csv.writer(model_out)
    models_written = set()
    with open(os.path.join(RAW, "ref", "ACFTREF.txt"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            code = row["CODE"].strip()
            if code in used_models:
                model_writer.writerow([code, row["MFR"].strip()[:40], row["MODEL"].strip()[:40],
                                       int(row["NO-ENG"]), int(row["NO-SEATS"])])
                models_written.add(code)
    model_out.close()

    aircraft_out = open(os.path.join(CLEAN, "aircraft.csv"), "w", newline="")
    aircraft_writer = csv.writer(aircraft_out)
    matched = 0
    for tail in sorted(used_tails):
        if tail in tail_info and tail_info[tail][0] in models_written:
            aircraft_writer.writerow([tail, tail_info[tail][0], tail_info[tail][1]])
            matched = matched + 1
        else:
            # Not in today's FAA registry (sold abroad, retired, or a bad tail value):
            # keep the row with NULL details so no flights are dropped.
            aircraft_writer.writerow([tail, NULL, NULL])
    aircraft_out.close()
    print(f"Aircraft: {len(used_tails)} tails, {matched} matched to FAA, {len(models_written)} models")


def clean_weather():
    out = open(os.path.join(CLEAN, "weather_hour.csv"), "w", newline="")
    writer = csv.writer(out)
    total = 0
    for path in sorted(glob.glob(os.path.join(RAW, "weather", "*.json"))):
        airport = os.path.basename(path)[0:3]
        with open(path) as f:
            hourly = json.load(f)["hourly"]
        for i in range(len(hourly["time"])):
            values = []
            for name in ["temperature_2m", "precipitation", "rain", "weather_code", "cloud_cover",
                         "wind_speed_10m", "wind_gusts_10m", "relative_humidity_2m"]:
                value = hourly[name][i]
                if value is None:
                    values.append(NULL)
                else:
                    values.append(value)
            obs_time = hourly["time"][i].replace("T", " ") + ":00"
            writer.writerow([airport, obs_time] + values)
            total = total + 1
    out.close()
    print(f"Weather rows: {total}")


def main():
    os.makedirs(CLEAN, exist_ok=True)
    used_airports, used_carriers, used_tails = clean_flights()
    clean_airports(used_airports)
    clean_carriers(used_carriers)
    clean_aircraft(used_tails)
    clean_weather()
    with open(os.path.join(CLEAN, "cancellation_reason.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["A", "Carrier"])
        writer.writerow(["B", "Weather"])
        writer.writerow(["C", "National Air System"])
        writer.writerow(["D", "Security"])


if __name__ == "__main__":
    main()

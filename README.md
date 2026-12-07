# DSCI 551 Project: Flights and Weather at LA Airports

John Zargaryan · USC DSCI 551 · Fall 2026 · solo project

A MySQL 8 database of every domestic flight into or out of LAX, BUR, LGB, SNA and ONT
from January 2023 to December 2025 (1,861,858 flights), joined with hourly weather
(131,520 hours), plus physical-design experiments, a Firebase Realtime Database subset,
and a Streamlit app. See the final report for the full write-up.

## Folder layout

| Path | What it is |
| --- | --- |
| `scripts/01_download_bts.py` | Downloads the 36 monthly BTS On-Time Performance zips (with retries) |
| `scripts/02_download_weather.py` | Calls the Open-Meteo archive API (5 airports × 12 quarters) |
| `scripts/03_clean.py` | Filters LA flights, converts times, splits delay causes, builds every table's CSV |
| `scripts/04_load_mysql.py` | Runs `sql/schema.sql`, bulk-loads parent tables first, runs `sql/indexes.sql`, integrity checks |
| `scripts/config.py` | MySQL connection settings and the Firebase URL (override with environment variables) |
| `scripts/queries.py` | The query workload Q1–Q11, the single source of the SQL (run it to regenerate `sql/queries.sql`) |
| `sql/schema.sql` | The 8-table schema with PKs, FKs, UNIQUE and CHECK constraints |
| `sql/indexes.sql` | The final physical design (indexes, generated column, histograms), each with its reason |
| `sql/queries.sql` | Q1–Q11 with default parameters, runnable in the `mysql` client |
| `experiments/run_experiments.py` | Experiments E1–E14: EXPLAIN / EXPLAIN ANALYZE, timings and counters for each design |
| `experiments/export_results_md.py` | Turns `results.json` into the readable `results.md` |
| `experiments/results/` | `results.json` (raw), `results.md` (readable), `firebase_demo.json`, `run_log.txt` |
| `firebase/load_firebase.py` | Loads `/daily_summary` and the Feb 2024 `/flights` sample through the REST API |
| `firebase/firebase_demo.py` | Seven Firebase operations, each timed against the MySQL equivalent |
| `firebase/rules.json` | Realtime Database rules, including the `.indexOn` entries |
| `app/app.py` | Streamlit interface (database overview, workload queries, flight lookup, live index experiment, experiment results, Firebase) |
| `report/John_Zargaryan_DSCI551_Final_Report.pdf` | The final report (sections A–J) |
| `John_Z_551_Proposal.pdf` | The project proposal |
| `data/pipeline_log.txt` | Output of the full pipeline run used in the report |

The raw and cleaned data (`data/raw`, `data/clean`, about 1.5 GB) are not included; the
scripts re-download and rebuild them.

## How to reproduce

Tested on Ubuntu 24.04 (WSL2) with Python 3.12 and MySQL 8.0.46.
EXPLAIN ANALYZE needs MySQL 8.0.18 or newer.

```bash
# 1. MySQL and a project user
sudo apt install -y mysql-server
sudo service mysql start
sudo mysql -e "CREATE USER 'dsci551'@'localhost' IDENTIFIED BY 'dsci551_project';
               GRANT ALL PRIVILEGES ON *.* TO 'dsci551'@'localhost';"

# 2. Python environment
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 3. Data pipeline (download ~1.5 h, then ~4 min to clean and load)
mkdir -p data/raw/ref && cd data/raw/ref
curl -O https://davidmegginson.github.io/ourairports-data/airports.csv
curl -o L_UNIQUE_CARRIERS.csv "https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_haVdhR_PNeeVRef"
curl -A "Mozilla/5.0" -O https://registry.faa.gov/database/ReleasableAircraft.zip
python3 -c "import zipfile; z = zipfile.ZipFile('ReleasableAircraft.zip'); z.extract('MASTER.txt'); z.extract('ACFTREF.txt')"
cd ../../..
.venv/bin/python scripts/01_download_bts.py
.venv/bin/python scripts/02_download_weather.py
.venv/bin/python scripts/03_clean.py
.venv/bin/python scripts/04_load_mysql.py

# 4. Experiments (~25 min) and the readable summary
.venv/bin/python experiments/run_experiments.py
.venv/bin/python experiments/export_results_md.py

# 5. Firebase (paste firebase/rules.json into the console's Rules tab first)
export FIREBASE_URL=https://<your-project>-default-rtdb.firebaseio.com
.venv/bin/python firebase/load_firebase.py
.venv/bin/python firebase/firebase_demo.py

# 6. The app
.venv/bin/streamlit run app/app.py
```

## Notes

- Code style: plain loops and clear names, with comments explaining why each step is done.
- `flight_lab` and `weather_lab` are copies used only by the experiments. They have no
  foreign-key indexes, so a "no index" baseline is possible.
- Weather is Open-Meteo reanalysis data (CC BY 4.0), not airport station readings.

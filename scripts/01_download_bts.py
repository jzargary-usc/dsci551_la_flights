"""
Step 1: Download the 36 monthly BTS On-Time Performance zip files (Jan 2023 - Dec 2025).

Why this script exists:
- The BTS server is slow and often drops connections, so we download ONE file at a
  time and retry when a download fails.
- We save each zip to data/raw/bts/. If a file is already there and complete, we skip
  it, so the script can be re-run safely after a crash.
"""
import os
import time
import zipfile
import requests

BASE_URL = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "bts")
YEARS = [2023, 2024, 2025]
MAX_TRIES = 8


def zip_is_ok(path):
    # A half-downloaded zip is corrupt, so we test it before trusting it.
    try:
        with zipfile.ZipFile(path) as z:
            bad_file = z.testzip()
            return bad_file is None
    except Exception:
        return False


def download_one(year, month):
    url = BASE_URL.format(year=year, month=month)
    out_path = os.path.join(OUT_DIR, f"bts_{year}_{month:02d}.zip")

    if os.path.exists(out_path) and zip_is_ok(out_path):
        print(f"{year}-{month:02d}: already downloaded, skipping")
        return True

    for attempt in range(1, MAX_TRIES + 1):
        try:
            print(f"{year}-{month:02d}: downloading (attempt {attempt})...", flush=True)
            # stream=True writes the file in pieces instead of holding 30-60 MB in memory
            with requests.get(url, stream=True, timeout=120) as response:
                response.raise_for_status()
                tmp_path = out_path + ".part"
                with open(tmp_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)
            if zip_is_ok(tmp_path):
                os.replace(tmp_path, out_path)
                size_mb = os.path.getsize(out_path) / 1e6
                print(f"{year}-{month:02d}: done ({size_mb:.1f} MB)", flush=True)
                return True
            print(f"{year}-{month:02d}: zip was corrupt, retrying", flush=True)
        except Exception as error:
            print(f"{year}-{month:02d}: failed ({error})", flush=True)
        # Wait longer after each failure so we don't hammer a struggling server
        time.sleep(10 * attempt)

    print(f"{year}-{month:02d}: GAVE UP after {MAX_TRIES} tries", flush=True)
    return False


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    failed = []
    for year in YEARS:
        for month in range(1, 13):
            ok = download_one(year, month)
            if not ok:
                failed.append(f"{year}-{month:02d}")
    if len(failed) == 0:
        print("All 36 months downloaded.")
    else:
        print("These months failed, re-run the script:", failed)


if __name__ == "__main__":
    main()

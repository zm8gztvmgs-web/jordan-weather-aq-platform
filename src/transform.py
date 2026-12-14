import argparse
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent

RENAME = {
    "temperature_2m": "temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "precipitation": "precipitation_mm",
    "wind_speed_10m": "wind_speed_kmh",
}
MEASURES = ["temperature_c", "humidity_pct", "precipitation_mm",
            "wind_speed_kmh", "pm10", "pm2_5"]


def load_cities():
    with open(ROOT / "config" / "cities.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["cities"]


def flatten_hourly(payload: dict, city_name: str, lat: float, lon: float) -> pd.DataFrame:
    """Turn the API's parallel arrays into one row per hour, with time in UTC."""
    df = pd.DataFrame(payload["hourly"])
    local_time = pd.to_datetime(df["time"])
    offset = payload.get("utc_offset_seconds", 0)
    df["observed_at_utc"] = local_time - pd.to_timedelta(offset, unit="s")
    df["timezone"] = payload.get("timezone")
    df = df.drop(columns=["time"])
    df.insert(0, "city_name", city_name)
    df.insert(1, "latitude", lat)
    df.insert(2, "longitude", lon)
    return df


def standardize(df: pd.DataFrame) -> pd.DataFrame:
    """Rename columns and force numeric types. Missing values stay NULL (NaN)."""
    df = df.rename(columns=RENAME)
    for col in MEASURES:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def drop_exact_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates().reset_index(drop=True)


def read_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)



def transform_day(run_date: date, run_id: str) -> pd.DataFrame:
    frames = []
    failures = []

    for city in load_cities():
        name = city["name"]
        lat = city["latitude"]
        lon = city["longitude"]

        w_path = (
            ROOT / "data" / "raw" / "weather"
            / run_date.isoformat() / f"{name}.json"
        )
        a_path = (
            ROOT / "data" / "raw" / "air_quality"
            / run_date.isoformat() / f"{name}.json"
        )

        try:
            if not w_path.exists():
                raise FileNotFoundError(f"Missing weather file: {w_path}")

            if not a_path.exists():
                raise FileNotFoundError(f"Missing air quality file: {a_path}")

            weather = standardize(
                flatten_hourly(read_json(w_path), name, lat, lon)
            )

            aq = standardize(
                flatten_hourly(read_json(a_path), name, lat, lon)
            )

            aq = aq.drop(
                columns=["latitude", "longitude", "timezone"]
            )

            merged = weather.merge(
                aq,
                on=["city_name", "observed_at_utc"],
                how="outer",
                validate="one_to_one"
            )

            merged["source_file"] = (
                f"{w_path.relative_to(ROOT).as_posix()};"
                f"{a_path.relative_to(ROOT).as_posix()}"
            )

            log.info("%s | %d rows", name, len(merged))
            frames.append(merged)

        except Exception as e:
            log.exception("Transformation failed for city %s", name)
            failures.append((name, str(e)))

    if failures:
        raise RuntimeError(
            f"Transformation failed for these cities: {failures}"
        )

    if not frames:
        raise RuntimeError("No city data was transformed.")

    df = pd.concat(frames, ignore_index=True)
    check_duplicate_business_keys(df)

    df["ingested_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    df["pipeline_run_id"] = run_id

    return df



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run_date", default=date.today().isoformat(), help="YYYY-MM-DD")
    args = parser.parse_args()
    run_date = datetime.strptime(args.run_date, "%Y-%m-%d").date()
    run_id = f"run_{run_date}_{datetime.now():%H%M%S}"

    df = transform_day(run_date, run_id)

    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{run_date}.csv"
    df.to_csv(out_path, index=False)

    log.info("Total rows: %d | nulls per column:\n%s", len(df), df.isna().sum().to_string())
    log.info("Saved to %s", out_path)


if __name__ == "__main__":
    main()

def check_duplicate_business_keys(df: pd.DataFrame) -> None:
    """Detect repeated city-hour records before database constraints apply."""
    duplicate_mask = df.duplicated(
        subset=["city_name", "observed_at_utc"],
        keep=False
    )

    duplicates = df.loc[
        duplicate_mask,
        ["city_name", "observed_at_utc"]
    ]

    if not duplicates.empty:
        log.error(
            "Found %d rows with duplicate city-hour keys:\n%s",
            len(duplicates),
            duplicates.head(20).to_string(index=False)
        )

        raise ValueError(
            f"Found {len(duplicates)} rows with duplicate "
            "city_name + observed_at_utc keys"
        )

    log.info("Duplicate business-key check passed.")

import argparse
import logging
import os
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

COLUMNS = [
    "city_name", "latitude", "longitude", "observed_at_utc", "timezone",
    "temperature_c", "humidity_pct", "precipitation_mm", "wind_speed_kmh",
    "pm2_5", "pm10", "source_file", "ingested_at", "pipeline_run_id",
]


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )


def load_staging(csv_path: Path) -> int:
    df = pd.read_csv(csv_path)[COLUMNS]
    df = df.astype(object).where(df.notna(), None)  # NaN -> NULL
    rows = list(df.itertuples(index=False, name=None))

    conn = get_connection()
    try:
        with conn:  # one transaction: commit on success, rollback on error
            with conn.cursor() as cur:
                cur.execute("TRUNCATE staging.raw_hourly")
                execute_values(
                    cur,
                    f"INSERT INTO staging.raw_hourly ({', '.join(COLUMNS)}) VALUES %s",
                    rows,
                )
    finally:
        conn.close()
    return len(rows)


def load_warehouse() -> int:
    """Run the upsert SQL inside one transaction."""
    sql = (ROOT / "sql" / "07_load_fact.sql").read_text(encoding="utf-8")
    conn = get_connection()
    try:
        with conn:  # commit on success, rollback if anything fails
            with conn.cursor() as cur:
                cur.execute(sql)
                return cur.rowcount
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run_date", default=date.today().isoformat(), help="YYYY-MM-DD")
    args = parser.parse_args()
    run_date = datetime.strptime(args.run_date, "%Y-%m-%d").date()

    csv_path = ROOT / "data" / "processed" / f"{run_date}.csv"
    n = load_staging(csv_path)
    log.info("Loaded %d rows into staging.raw_hourly from %s", n, csv_path)
    m = load_warehouse()
    log.info("Upserted %d rows into warehouse.fact_hourly_conditions", m)


if __name__ == "__main__":
    main()
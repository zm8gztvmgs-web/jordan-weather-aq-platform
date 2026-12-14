import argparse
import logging
import sys
from pathlib import Path

import yaml

from src.load import get_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_ROWS_PER_CITY = 24
FACT_TABLE = "fact_hourly_conditions"
STAGING_TABLE = "raw_hourly"
CRITICAL = {"rows_per_city", "no_null_keys", "no_duplicate_keys"}


def expected_cities():
    with open(ROOT / "config" / "cities.yaml", encoding="utf-8") as f:
        return [city["name"] for city in yaml.safe_load(f)["cities"]]


def scalar(cur, sql, params=None):
    cur.execute(sql, params)
    return cur.fetchone()[0]


def result(name, status, value, threshold, run_id, table=FACT_TABLE):
    return {"check_name": name, "table_name": table, "status": status,
            "observed_value": value, "threshold": threshold, "pipeline_run_id": run_id}


def check_no_null_keys(cur, run_id):
    """FR-Q2 (critical): checked on staging, because the fact table's primary key already blocks NULL keys."""
    value = scalar(cur, """
        SELECT COUNT(*)
        FROM staging.raw_hourly
        WHERE pipeline_run_id = %s
          AND (city_name IS NULL OR observed_at_utc IS NULL)
    """, (run_id,))
    return result("no_null_keys", "PASS" if value == 0 else "FAIL", value, 0, run_id, STAGING_TABLE)


def check_no_duplicates(cur, run_id):
    """FR-Q4 (critical): duplicate city-hour keys in staging, before they reach the warehouse upsert."""
    value = scalar(cur, """
        SELECT COALESCE(SUM(duplicate_count - 1), 0)
        FROM (
            SELECT COUNT(*) AS duplicate_count
            FROM staging.raw_hourly
            WHERE pipeline_run_id = %s
            GROUP BY city_name, observed_at_utc
            HAVING COUNT(*) > 1
        ) d
    """, (run_id,))
    return result("no_duplicate_keys", "PASS" if value == 0 else "FAIL", value, 0, run_id, STAGING_TABLE)


def check_row_count(cur, run_id):
    """FR-Q1 (critical): every configured city must have 24 warehouse rows for the run.
    A city with no rows at all counts as 0."""
    cur.execute("""
        SELECT c.city_name, COUNT(*)
        FROM warehouse.fact_hourly_conditions f
        JOIN warehouse.dim_city c ON c.city_id = f.city_id
        WHERE f.pipeline_run_id = %s
        GROUP BY c.city_name
    """, (run_id,))
    actual_counts = dict(cur.fetchall())

    city_counts = {city: actual_counts.get(city, 0) for city in expected_cities()}
    incorrect = {city: n for city, n in city_counts.items() if n != EXPECTED_ROWS_PER_CITY}

    for city, n in city_counts.items():
        log.info("Rows by city | %s | %d", city, n)
    if incorrect:
        log.error("Incorrect row counts by city: %s", incorrect)

    minimum = min(city_counts.values(), default=0)
    return result("rows_per_city", "FAIL" if incorrect else "PASS",
                  minimum, EXPECTED_ROWS_PER_CITY, run_id)


def check_ranges(cur, run_id):
    """FR-Q3: values must be physically plausible."""
    value = scalar(cur, """
        SELECT COUNT(*)
        FROM warehouse.fact_hourly_conditions
        WHERE pipeline_run_id = %s
          AND (
              temperature_c NOT BETWEEN -20 AND 55
              OR humidity_pct NOT BETWEEN 0 AND 100
              OR precipitation_mm < 0
              OR wind_speed_kmh < 0
              OR pm2_5 < 0
              OR pm10 < 0
          )
    """, (run_id,))
    return result("values_in_range", "PASS" if value == 0 else "FAIL", value, 0, run_id)


def check_freshness(cur, run_id):
    """FR-Q5: newest observation (not in the future) should be at most 2 hours old."""
    value = scalar(cur, """
        SELECT COALESCE(
            EXTRACT(EPOCH FROM ((now() AT TIME ZONE 'UTC') - MAX(observed_at_utc))) / 3600,
            9999
        )
        FROM warehouse.fact_hourly_conditions
        WHERE pipeline_run_id = %s
          AND observed_at_utc <= (now() AT TIME ZONE 'UTC')
    """, (run_id,))
    value = round(float(value), 1)
    return result("freshness_hours", "PASS" if value <= 2 else "WARN", value, 2, run_id)


STAGING_CHECKS = [check_no_null_keys, check_no_duplicates]
WAREHOUSE_CHECKS = [check_row_count, check_ranges, check_freshness]
CHECKS = STAGING_CHECKS + WAREHOUSE_CHECKS


def latest_run_id():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT pipeline_run_id
                FROM staging.raw_hourly
                ORDER BY ingested_at DESC
                LIMIT 1
            """)
            row = cur.fetchone()
            return row[0] if row else None
    finally:
        conn.close()


def run_checks(run_id, checks=CHECKS):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                results = [check(cur, run_id) for check in checks]
                for r in results:
                    cur.execute("""
                        INSERT INTO warehouse.dq_results
                            (check_name, table_name, status, observed_value, threshold, pipeline_run_id)
                        VALUES (%(check_name)s, %(table_name)s, %(status)s,
                                %(observed_value)s, %(threshold)s, %(pipeline_run_id)s)""", r)
    finally:
        conn.close()
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run_id", default=None)
    args = parser.parse_args()

    run_id = args.run_id or latest_run_id()
    if run_id is None:
        log.error("No pipeline_run_id found in staging. Cannot run quality checks.")
        sys.exit(1)

    results = run_checks(run_id)
    for r in results:
        log.info("%-20s %-5s value=%s threshold=%s",
                 r["check_name"], r["status"], r["observed_value"], r["threshold"])

    failed = [r["check_name"] for r in results
              if r["status"] == "FAIL" and r["check_name"] in CRITICAL]
    if failed:
        log.error("Critical checks failed: %s. Stopping the pipeline.", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
import argparse
import logging
import sys

from src.load import get_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

TABLE = "fact_hourly_conditions"
CRITICAL = {"no_null_keys", "no_duplicate_keys"}


def scalar(cur, sql, params=None):
    cur.execute(sql, params)
    return cur.fetchone()[0]


def result(name, status, value, threshold, run_id):
    return {"check_name": name, "table_name": TABLE, "status": status,
            "observed_value": value, "threshold": threshold, "pipeline_run_id": run_id}


def check_row_count(cur, run_id):
    """FR-Q1: every city should have 24 rows for the run."""
    value = scalar(cur, """
        SELECT COALESCE(MIN(n), 0) FROM (
            SELECT COUNT(*) AS n FROM warehouse.fact_hourly_conditions
            WHERE pipeline_run_id = %s GROUP BY city_id) t""", (run_id,))
    return result("rows_per_city_min", "PASS" if value >= 24 else "WARN", value, 24, run_id)


def check_no_null_keys(cur, run_id):
    """FR-Q2 (critical)."""
    value = scalar(cur, """
        SELECT COUNT(*) FROM warehouse.fact_hourly_conditions
        WHERE city_id IS NULL OR observed_at_utc IS NULL""")
    return result("no_null_keys", "PASS" if value == 0 else "FAIL", value, 0, run_id)


def check_ranges(cur, run_id):
    """FR-Q3: values must be physically plausible."""
    value = scalar(cur, """
        SELECT COUNT(*) FROM warehouse.fact_hourly_conditions
        WHERE temperature_c NOT BETWEEN -20 AND 55
           OR humidity_pct NOT BETWEEN 0 AND 100
           OR precipitation_mm < 0 OR wind_speed_kmh < 0
           OR pm2_5 < 0 OR pm10 < 0""")
    return result("values_in_range", "PASS" if value == 0 else "FAIL", value, 0, run_id)


def check_no_duplicates(cur, run_id):
    """FR-Q4 (critical)."""
    value = scalar(cur, """
        SELECT COUNT(*) FROM (
            SELECT 1 FROM warehouse.fact_hourly_conditions
            GROUP BY city_id, observed_at_utc HAVING COUNT(*) > 1) d""")
    return result("no_duplicate_keys", "PASS" if value == 0 else "FAIL", value, 0, run_id)


def check_freshness(cur, run_id):
    """FR-Q5: newest observation (not in the future) should be at most 2 hours old."""
    value = scalar(cur, """
        SELECT COALESCE(EXTRACT(EPOCH FROM ((now() AT TIME ZONE 'UTC') - MAX(observed_at_utc))) / 3600, 9999)
        FROM warehouse.fact_hourly_conditions
        WHERE observed_at_utc <= (now() AT TIME ZONE 'UTC')""")
    value = round(float(value), 1)
    return result("freshness_hours", "PASS" if value <= 2 else "WARN", value, 2, run_id)

CHECKS = [check_row_count, check_no_null_keys, check_ranges, check_no_duplicates, check_freshness]
def latest_run_id():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT pipeline_run_id FROM staging.raw_hourly LIMIT 1")
            row = cur.fetchone()
            return row[0] if row else None
    finally:
        conn.close()


def run_checks(run_id):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                results = [check(cur, run_id) for check in CHECKS]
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
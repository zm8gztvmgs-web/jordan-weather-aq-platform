from datetime import datetime

from src.extract import extract_air_quality, extract_weather, load_cities
from src.load import load_staging, load_warehouse
from src.quality import CRITICAL, STAGING_CHECKS, WAREHOUSE_CHECKS, run_checks
from src.transform import ROOT, transform_day


def _to_date(run_date: str):
    return datetime.strptime(run_date, "%Y-%m-%d").date()


def _extract_all_cities(extract_function, run_date):
    """Try every city; raise at the end if any city failed."""
    failures = []

    for city in load_cities():
        try:
            extract_function(city, run_date)
        except Exception as e:
            failures.append(f"{city['name']}: {e}")

    if failures:
        raise RuntimeError(
            "Extraction failed for some cities:\n" + "\n".join(failures)
        )


def task_extract_weather(run_date: str):
    d = _to_date(run_date)
    _extract_all_cities(extract_weather, d)


def task_extract_air_quality(run_date: str):
    d = _to_date(run_date)
    _extract_all_cities(extract_air_quality, d)


def task_transform(run_date: str, run_id: str):
    d = _to_date(run_date)
    df = transform_day(d, run_id)
    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / f"{d}.csv", index=False)


def task_load_staging(run_date: str):
    d = _to_date(run_date)
    load_staging(ROOT / "data" / "processed" / f"{d}.csv")


def _run_and_raise(run_id: str, checks):
    """Run the checks, store the results, and fail the task if a critical check failed."""
    results = run_checks(run_id, checks)
    failed = [r["check_name"] for r in results
              if r["status"] == "FAIL" and r["check_name"] in CRITICAL]
    if failed:
        raise ValueError(f"Critical data quality checks failed: {failed}")


def task_check_staging(run_id: str):
    """Runs before load_warehouse: key checks on staging."""
    _run_and_raise(run_id, STAGING_CHECKS)


def task_load_warehouse():
    load_warehouse()


def task_quality(run_id: str):
    """Runs after load_warehouse: row counts, ranges and freshness on the fact table."""
    _run_and_raise(run_id, WAREHOUSE_CHECKS)
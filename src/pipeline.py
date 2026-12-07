from datetime import datetime

from src.extract import extract_air_quality, extract_weather, load_cities
from src.load import load_staging, load_warehouse
from src.quality import CRITICAL, run_checks
from src.transform import ROOT, transform_day


def _to_date(run_date: str):
    return datetime.strptime(run_date, "%Y-%m-%d").date()


def task_extract_weather(run_date: str):
    d = _to_date(run_date)
    for city in load_cities():
        extract_weather(city, d)


def task_extract_air_quality(run_date: str):
    d = _to_date(run_date)
    for city in load_cities():
        extract_air_quality(city, d)


def task_transform(run_date: str, run_id: str):
    d = _to_date(run_date)
    df = transform_day(d, run_id)
    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / f"{d}.csv", index=False)


def task_load_staging(run_date: str):
    d = _to_date(run_date)
    load_staging(ROOT / "data" / "processed" / f"{d}.csv")


def task_load_warehouse():
    load_warehouse()


def task_quality(run_id: str):
    results = run_checks(run_id)
    failed = [r["check_name"] for r in results
              if r["status"] == "FAIL" and r["check_name"] in CRITICAL]
    if failed:
        raise ValueError(f"Critical data quality checks failed: {failed}")
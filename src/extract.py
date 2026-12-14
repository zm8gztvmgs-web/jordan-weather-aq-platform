import argparse
import json
import logging
import time
from datetime import date, datetime
from pathlib import Path

import requests
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def load_cities():
    with open(ROOT / "config" / "cities.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["cities"]


def fetch_with_retry(url, params, max_attempts=3):
    """Call the API; up to 3 attempts, waiting 1s then 2s between them (exponential backoff)."""
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            log.warning("Attempt %d/%d failed: %s", attempt, max_attempts, e)
            if attempt == max_attempts:
                raise
            time.sleep(2 ** (attempt - 1))


def save_raw(payload, source, run_date, city_name):
    folder = ROOT / "data" / "raw" / source / run_date.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{city_name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    return path


def extract_weather(city, run_date):
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "start_date": run_date.isoformat(),
        "end_date": run_date.isoformat(),
        "timezone": "auto",
    }
    payload = fetch_with_retry(WEATHER_URL, params)
    path = save_raw(payload, "weather", run_date, city["name"])
    log.info("weather | %s | %d records | %s", city["name"], len(payload["hourly"]["time"]), path)


def extract_air_quality(city, run_date):
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": "pm10,pm2_5",
        "start_date": run_date.isoformat(),
        "end_date": run_date.isoformat(),
        "timezone": "auto",
    }
    payload = fetch_with_retry(AQ_URL, params)
    path = save_raw(payload, "air_quality", run_date, city["name"])
    log.info("air_quality | %s | %d records | %s", city["name"], len(payload["hourly"]["time"]), path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--run_date",
        default=date.today().isoformat(),
        help="YYYY-MM-DD"
    )
    args = parser.parse_args()
    run_date = datetime.strptime(args.run_date, "%Y-%m-%d").date()

    cities = load_cities()
    failures = []

    for city in cities:
        city_name = city["name"]

        for source, extract_func in [
            ("weather", extract_weather),
            ("air_quality", extract_air_quality),
        ]:
            try:
                extract_func(city, run_date)
            except Exception as e:
                log.exception(
                    "%s failed for city %s: %s",
                    source, city_name, e
                )
                failures.append({
                    "city": city_name,
                    "source": source,
                    "error": str(e)
                })

    if failures:
        log.error("Extraction completed with %d failures:", len(failures))
        for failure in failures:
            log.error(
                "City=%s | Source=%s | Error=%s",
                failure["city"],
                failure["source"],
                failure["error"]
            )

        raise RuntimeError(
            f"Extraction failed for {len(failures)} city/source tasks"
        )

    log.info(
        "Extraction completed successfully for all %d cities.",
        len(cities)
    )
if __name__ == "__main__":
    main()
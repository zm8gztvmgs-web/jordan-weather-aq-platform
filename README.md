# Jordan Weather & Air Quality Data Platform

An end-to-end data engineering project: hourly weather and air quality data for six
Jordanian cities (Amman, Irbid, Zarqa, Aqaba, Madaba, Salt), ingested from the
Open-Meteo APIs, modeled in PostgreSQL, checked for quality, orchestrated with
Airflow, and visualized in Metabase.

## Architecture
Open-Meteo APIs -> raw JSON (data/raw) -> staging (pandas, typed, UTC) -> warehouse
(star schema in PostgreSQL) -> Metabase dashboard. Airflow runs the chain daily.
More: docs/architecture.md and docs/data_dictionary.md.

## Stack
Python 3.11+, pandas, requests, PostgreSQL 15, Docker Compose, Apache Airflow 2.10,
Metabase, pytest.

## Setup
1. Clone the repo.
2. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` (letters and numbers only).
3. Start the services: `docker compose up -d`
4. Create the schemas and tables once, running these files in order:
   `docker compose exec db psql -U weather_user -d weather_db -f /sql/<file>.sql`
   for 01_create_schemas, 02_create_staging, 04_dim_city, 05_dim_date_time,
   06_fact_hourly_conditions, 09_create_dq_results.
5. Create the Airflow database once:
   `docker compose exec db psql -U weather_user -d weather_db -c "CREATE DATABASE airflow;"`
6. Airflow: http://localhost:8081 (user `admin`, password from
   `docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt`).
   Enable the `weather_aq_daily` DAG.
7. Metabase: http://localhost:3001, connect to host `db`, database `weather_db`.

## Run manually
```
python src/extract.py --run_date 2026-12-03
python src/transform.py --run_date 2026-12-03
python src/load.py --run_date 2026-12-03
python -m src.quality
python -m pytest -v
```

## Data quality
Checks write to `warehouse.dq_results`: rows per city, null keys, duplicate keys,
value ranges, and freshness. Critical failures stop the pipeline.

## Dashboard
![Dashboard](docs/dashboard_screenshots/dashboard.png)

## Design notes
- Loads are idempotent: upsert on (city_id, observed_at_utc), inside a transaction.
- Time is stored in UTC; the local timezone is kept as a column.
- Missing values stay NULL and are never filled with zero.
- Credentials live in `.env` (git-ignored); `.env.example` is committed.
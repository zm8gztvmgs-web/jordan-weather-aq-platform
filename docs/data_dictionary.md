# Data Dictionary

## warehouse.dim_city
| Column | Type | Description |
|---|---|---|
| city_id | SERIAL PK | Surrogate key |
| city_name | VARCHAR(50) | Unique city name |
| latitude, longitude | NUMERIC(8,4) | City coordinates |

## warehouse.dim_date
| Column | Type | Description |
|---|---|---|
| date_id | INTEGER PK | YYYYMMDD |
| full_date | DATE | Calendar date |
| year, month | SMALLINT | |
| day_of_week | VARCHAR(10) | Day name |
| is_weekend | BOOLEAN | Friday or Saturday |

## warehouse.dim_time
| Column | Type | Description |
|---|---|---|
| time_id | SMALLINT PK | Same as hour_of_day |
| hour_of_day | SMALLINT | UTC hour (0-23) |
| is_daytime | BOOLEAN | Roughly 06:00-17:59 Jordan time |

## warehouse.fact_hourly_conditions
| Column | Type | Description |
|---|---|---|
| city_id, date_id, time_id | FK | Link to dimensions |
| observed_at_utc | TIMESTAMP | Observation hour in UTC |
| temperature_c | NUMERIC(5,2) | Air temperature, Celsius |
| humidity_pct | NUMERIC(5,2) | Relative humidity, 0-100 |
| precipitation_mm | NUMERIC(6,2) | Rainfall in the hour |
| wind_speed_kmh | NUMERIC(6,2) | Wind speed at 10 m |
| pm2_5, pm10 | NUMERIC(7,2) | Particulate matter, ug/m3 |
| loaded_at | TIMESTAMP | Load time |
| pipeline_run_id | TEXT | Run that wrote the row |

NULL means "no measurement", never zero.
## staging.raw_hourly
Same measurement columns as the fact table, plus: city_name, latitude, longitude,
timezone, source_file (paths of the raw JSON files), ingested_at (UTC load time),
pipeline_run_id. The table is truncated and reloaded on every run.

## warehouse.dq_results
| Column | Type | Description |
|---|---|---|
| check_id | SERIAL PK | Check identifier |
| check_name | VARCHAR(100) | e.g. values_in_range |
| table_name | VARCHAR(100) | Table checked |
| status | VARCHAR(10) | PASS / FAIL / WARN |
| observed_value | NUMERIC | Count or metric |
| threshold | NUMERIC | Expected limit |
| run_at | TIMESTAMP | Check time |
| pipeline_run_id | TEXT | Run that was checked |

## Data quality rules
- `no_null_keys` (critical): no NULL city_name or observed_at_utc in `staging.raw_hourly`.
  It is checked on staging because the fact table's primary key already prevents NULL keys there.
- `no_duplicate_keys` (critical): no duplicate (city_name, observed_at_utc) in `staging.raw_hourly`,
  for the same reason: the fact table's primary key already blocks duplicates.
- `rows_per_city` (critical): every city in `config/cities.yaml` must have exactly 24 rows in the
  fact table for the run. A city with no rows at all counts as 0, so it fails the check.
- `values_in_range`: temperature, humidity, rain, wind and PM values must be plausible.
- `freshness_hours`: hours since the newest real (not future) observation; WARN above 2 hours.
## PM2.5 threshold
Reference value: 15 ug/m3 (24-hour average), from the WHO global air quality
guidelines 2021.

Source: WHO (2021), "WHO global air quality guidelines: particulate matter (PM2.5
and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide", Geneva.
Link: (paste the who.int link here)

Note: the WHO value is defined for 24-hour averages (99th percentile, 3-4 exceedance
days per year). This project compares hourly values against it, so the count of
"hours above threshold" is an approximation.
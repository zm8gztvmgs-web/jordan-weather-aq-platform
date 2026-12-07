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
- Critical (stop the pipeline): no_null_keys, no_duplicate_keys
- Other checks: rows_per_city_min (24), values_in_range, freshness_hours (2)
## PM2.5 threshold
Reference value: 15 ug/m3 (24-hour average), from the WHO global air quality
guidelines 2021.

Source: WHO (2021), "WHO global air quality guidelines: particulate matter (PM2.5
and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide", Geneva.
Link: (paste the who.int link here)

Note: the WHO value is defined for 24-hour averages (99th percentile, 3-4 exceedance
days per year). This project compares hourly values against it, so the count of
"hours above threshold" is an approximation.
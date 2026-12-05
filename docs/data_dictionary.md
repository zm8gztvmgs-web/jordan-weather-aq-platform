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
# Architecture

## Data flow
Open-Meteo APIs -> RAW (JSON files) -> STAGING (clean, typed) -> WAREHOUSE (star schema) -> Dashboard

## Star schema

```
              dim_city
              (city_id PK)
                  |
dim_date -- fact_hourly_conditions -- dim_time
(date_id PK)  (city_id FK, date_id FK, time_id FK,   (time_id PK)
               observed_at_utc, measurements...)
```

**Grain:** one row per city per hour.
**Primary key:** (city_id, observed_at_utc).

## Why a star schema?
- City details are stored once in `dim_city`, not repeated on every fact row.
- Queries are simple: the fact table joined to small dimension tables.
- Adding a city or a date attribute does not touch the fact table.
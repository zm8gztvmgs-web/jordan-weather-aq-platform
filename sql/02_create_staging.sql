CREATE TABLE IF NOT EXISTS staging.raw_hourly (
    city_name        VARCHAR(50),
    latitude         NUMERIC(8,4),
    longitude        NUMERIC(8,4),
    observed_at_utc  TIMESTAMP,
    timezone         VARCHAR(50),
    temperature_c    NUMERIC(5,2),
    humidity_pct     NUMERIC(5,2),
    precipitation_mm NUMERIC(6,2),
    wind_speed_kmh   NUMERIC(6,2),
    pm2_5            NUMERIC(7,2),
    pm10             NUMERIC(7,2),
    source_file      TEXT,
    ingested_at      TIMESTAMP,
    pipeline_run_id  TEXT
);
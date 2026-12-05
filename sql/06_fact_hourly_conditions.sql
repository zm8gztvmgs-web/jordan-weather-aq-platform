CREATE TABLE IF NOT EXISTS warehouse.fact_hourly_conditions (
    city_id           INTEGER   NOT NULL REFERENCES warehouse.dim_city (city_id),
    date_id           INTEGER   NOT NULL REFERENCES warehouse.dim_date (date_id),
    time_id           SMALLINT  NOT NULL REFERENCES warehouse.dim_time (time_id),
    observed_at_utc   TIMESTAMP NOT NULL,
    temperature_c     NUMERIC(5,2),
    humidity_pct      NUMERIC(5,2),
    precipitation_mm  NUMERIC(6,2),
    wind_speed_kmh    NUMERIC(6,2),
    pm2_5             NUMERIC(7,2),
    pm10              NUMERIC(7,2),
    loaded_at         TIMESTAMP DEFAULT now(),
    pipeline_run_id   TEXT,
    PRIMARY KEY (city_id, observed_at_utc)
);
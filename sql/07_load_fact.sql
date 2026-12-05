INSERT INTO warehouse.fact_hourly_conditions (
    city_id, date_id, time_id, observed_at_utc,
    temperature_c, humidity_pct, precipitation_mm, wind_speed_kmh,
    pm2_5, pm10, pipeline_run_id, loaded_at
)
SELECT
    c.city_id, d.date_id, t.time_id, s.observed_at_utc,
    s.temperature_c, s.humidity_pct, s.precipitation_mm, s.wind_speed_kmh,
    s.pm2_5, s.pm10, s.pipeline_run_id, now()
FROM staging.raw_hourly s
JOIN warehouse.dim_city c ON c.city_name = s.city_name
JOIN warehouse.dim_date d ON d.full_date = s.observed_at_utc::date
JOIN warehouse.dim_time t ON t.hour_of_day = EXTRACT(HOUR FROM s.observed_at_utc)
ON CONFLICT (city_id, observed_at_utc)
DO UPDATE SET
    temperature_c    = EXCLUDED.temperature_c,
    humidity_pct     = EXCLUDED.humidity_pct,
    precipitation_mm = EXCLUDED.precipitation_mm,
    wind_speed_kmh   = EXCLUDED.wind_speed_kmh,
    pm2_5            = EXCLUDED.pm2_5,
    pm10             = EXCLUDED.pm10,
    pipeline_run_id  = EXCLUDED.pipeline_run_id,
    loaded_at        = now();
-- 1) Average PM2.5 per city, last 30 days
SELECT c.city_name,
       ROUND(AVG(f.pm2_5), 1) AS avg_pm2_5,
       MAX(f.pm2_5)           AS max_pm2_5,
       COUNT(*) FILTER (WHERE f.pm2_5 > 15) AS hours_above_15
FROM warehouse.fact_hourly_conditions f
JOIN warehouse.dim_city c ON c.city_id = f.city_id
WHERE f.observed_at_utc >= now() - INTERVAL '30 days'
GROUP BY c.city_name
ORDER BY avg_pm2_5 DESC;

-- 2) Average temperature: Aqaba vs Amman
SELECT c.city_name, ROUND(AVG(f.temperature_c), 1) AS avg_temp_c
FROM warehouse.fact_hourly_conditions f
JOIN warehouse.dim_city c ON c.city_id = f.city_id
WHERE c.city_name IN ('Aqaba', 'Amman')
  AND f.observed_at_utc >= now() - INTERVAL '30 days'
GROUP BY c.city_name;

-- 3) Average PM2.5 by hour of day and city (heatmap data)
SELECT t.hour_of_day, c.city_name, ROUND(AVG(f.pm2_5), 1) AS avg_pm2_5
FROM warehouse.fact_hourly_conditions f
JOIN warehouse.dim_city c ON c.city_id = f.city_id
JOIN warehouse.dim_time t ON t.time_id = f.time_id
GROUP BY t.hour_of_day, c.city_name
ORDER BY t.hour_of_day, c.city_name;
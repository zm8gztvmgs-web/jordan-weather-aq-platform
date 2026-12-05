CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_id      INTEGER PRIMARY KEY,     
    full_date    DATE NOT NULL UNIQUE,
    year         SMALLINT,
    month        SMALLINT,
    day_of_week  VARCHAR(10),
    is_weekend   BOOLEAN      
);

WITH days AS (
    SELECT d::date AS full_date
    FROM generate_series('2026-01-01'::date, '2027-12-31'::date, '1 day') AS g(d)
)
INSERT INTO warehouse.dim_date
SELECT
    to_char(full_date, 'YYYYMMDD')::int,
    full_date,
    EXTRACT(YEAR FROM full_date)::int,
    EXTRACT(MONTH FROM full_date)::int,
    trim(to_char(full_date, 'Day')),
    EXTRACT(ISODOW FROM full_date) IN (5, 6)
FROM days
ON CONFLICT (date_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS warehouse.dim_time (
    time_id      SMALLINT PRIMARY KEY,
    hour_of_day  SMALLINT NOT NULL UNIQUE, 
    is_daytime   BOOLEAN                   
);

INSERT INTO warehouse.dim_time (time_id, hour_of_day, is_daytime)
SELECT h, h, h BETWEEN 3 AND 14
FROM generate_series(0, 23) AS g(h)
ON CONFLICT (time_id) DO NOTHING;
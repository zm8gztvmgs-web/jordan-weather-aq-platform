CREATE TABLE IF NOT EXISTS warehouse.dim_city (
    city_id    SERIAL PRIMARY KEY,
    city_name  VARCHAR(50) NOT NULL UNIQUE,
    latitude   NUMERIC(8,4),
    longitude  NUMERIC(8,4)
);

INSERT INTO warehouse.dim_city (city_name, latitude, longitude) VALUES
    ('Amman',  31.9539, 35.9106),
    ('Irbid',  32.5556, 35.8500),
    ('Zarqa',  32.0728, 36.0880),
    ('Aqaba',  29.5267, 35.0078),
    ('Madaba', 31.7196, 35.7936),
    ('Salt',   32.0333, 35.7281)
ON CONFLICT (city_name) DO NOTHING;
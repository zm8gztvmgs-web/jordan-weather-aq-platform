CREATE TABLE IF NOT EXISTS warehouse.dq_results (
    check_id         SERIAL PRIMARY KEY,
    check_name       VARCHAR(100),
    table_name       VARCHAR(100),
    status           VARCHAR(10),      -- PASS / FAIL / WARN
    observed_value   NUMERIC,
    threshold        NUMERIC,
    run_at           TIMESTAMP DEFAULT now(),
    pipeline_run_id  TEXT
);
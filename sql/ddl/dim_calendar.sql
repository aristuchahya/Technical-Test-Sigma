-- Dimension: Calendar

CREATE TABLE IF NOT EXISTS epc_dw.dim_calendar (
    date_id     SERIAL PRIMARY KEY,
    date        DATE        NOT NULL UNIQUE,
    week        INT         NOT NULL,
    week_label  VARCHAR(20) NOT NULL,
    month       INT         NOT NULL,
    month_name  VARCHAR(20) NOT NULL,
    quarter     INT         NOT NULL,
    quarter_label VARCHAR(10) NOT NULL,
    year        INT         NOT NULL,
    day_of_week INT         NOT NULL,
    is_weekend  BOOLEAN     DEFAULT FALSE,
    fiscal_year INT
);

COMMENT ON TABLE epc_dw.dim_calendar IS 'Calendar dimension table for time-based analysis';

-- Seed calendar data (2023 - 2035)
INSERT INTO epc_dw.dim_calendar (date, week, week_label, month, month_name, quarter, quarter_label, year, day_of_week, is_weekend)
SELECT
    d::DATE,
    EXTRACT(WEEK FROM d::DATE)::INT,
    'W' || LPAD(EXTRACT(WEEK FROM d::DATE)::TEXT, 2, '0'),
    EXTRACT(MONTH FROM d::DATE)::INT,
    TO_CHAR(d::DATE, 'Month'),
    EXTRACT(QUARTER FROM d::DATE)::INT,
    'Q' || EXTRACT(QUARTER FROM d::DATE)::TEXT,
    EXTRACT(YEAR FROM d::DATE)::INT,
    EXTRACT(DOW FROM d::DATE)::INT,
    EXTRACT(DOW FROM d::DATE) IN (0, 6)
FROM generate_series('2023-01-01'::DATE, '2035-12-31'::DATE, '1 day'::INTERVAL) AS d
ON CONFLICT (date) DO NOTHING;

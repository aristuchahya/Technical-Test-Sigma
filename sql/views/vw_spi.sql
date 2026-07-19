-- Materialized View: SPI Summary

CREATE MATERIALIZED VIEW IF NOT EXISTS epc_dw.vw_spi AS
SELECT
    dp.project_id,
    dp.project_name,
    dd.discipline_id,
    dd.discipline_name,
    c.week AS report_week,
    c.week_label,
    c.year AS report_year,
    c.date,
    p.plan,
    p.actual,
    p.cumulative_plan,
    p.cumulative_actual,
    p.spi,
    p.status,
    p.traffic_light,
    -- SPI Trend (previous week SPI)
    LAG(p.spi) OVER (
        PARTITION BY p.project_id, p.discipline_id
        ORDER BY c.date
    ) AS previous_spi,
    -- SPI Change
    p.spi - LAG(p.spi) OVER (
        PARTITION BY p.project_id, p.discipline_id
        ORDER BY c.date
    ) AS spi_change
FROM epc_dw.fact_progress p
JOIN epc_dw.dim_project dp ON p.project_id = dp.project_id
JOIN epc_dw.dim_discipline dd ON p.discipline_id = dd.discipline_id
JOIN epc_dw.dim_calendar c ON p.date_id = c.date_id
ORDER BY dp.project_name, dd.sort_order, c.date;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vw_spi_pk
    ON epc_dw.vw_spi (project_id, discipline_id, date);

COMMENT ON MATERIALIZED VIEW epc_dw.vw_spi IS
    'SPI summary with week-over-week trend for Power BI';

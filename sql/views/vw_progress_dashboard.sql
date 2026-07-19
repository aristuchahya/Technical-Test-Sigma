-- Materialized View: Progress Dashboard

CREATE MATERIALIZED VIEW IF NOT EXISTS epc_dw.vw_progress_dashboard AS
SELECT
    p.project_id,
    dp.project_name,
    dp.project_code,
    dd.discipline_id,
    dd.discipline_name,
    dd.category AS discipline_category,
    c.date_id,
    c.date,
    c.week AS report_week,
    c.week_label,
    c.month AS report_month,
    c.month_name,
    c.quarter,
    c.year AS report_year,
    p.weight_factor,
    p.plan,
    p.recovery,
    p.actual,
    p.variance,
    p.cumulative_plan,
    p.cumulative_recovery,
    p.cumulative_actual,
    p.cumulative_variance,
    p.spi,
    p.traffic_light,
    p.status,
    CASE
        WHEN p.actual >= p.recovery THEN 'Green'
        WHEN p.actual = p.recovery THEN 'Yellow'
        WHEN p.actual < p.recovery THEN 'Red'
    END AS traffic_light_calculated,
    CASE
        WHEN p.spi > 1 THEN 'Ahead'
        WHEN p.spi = 1 THEN 'On Track'
        WHEN p.spi < 1 THEN 'Delay'
    END AS status_calculated
FROM epc_dw.fact_progress p
JOIN epc_dw.dim_project dp ON p.project_id = dp.project_id
JOIN epc_dw.dim_discipline dd ON p.discipline_id = dd.discipline_id
JOIN epc_dw.dim_calendar c ON p.date_id = c.date_id
ORDER BY p.project_id, c.date, dd.sort_order;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vw_dashboard_pk
    ON epc_dw.vw_progress_dashboard (project_id, discipline_id, date_id);

COMMENT ON MATERIALIZED VIEW epc_dw.vw_progress_dashboard IS
    'Denormalized progress view for Grafana dashboard consumption';

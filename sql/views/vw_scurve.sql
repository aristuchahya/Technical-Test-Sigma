-- Materialized View: S-Curve Data

CREATE MATERIALIZED VIEW IF NOT EXISTS epc_dw.vw_scurve AS
SELECT
    dp.project_id,
    dp.project_name,
    dd.discipline_id,
    dd.discipline_name,
    c.date_id,
    c.date,
    c.week AS report_week,
    c.week_label,
    c.month AS report_month,
    c.month_name,
    c.year AS report_year,
    p.cumulative_plan      AS baseline_plan,
    p.cumulative_recovery   AS recovery_plan,
    p.cumulative_actual     AS actual_progress,
    p.spi,
    p.status,
    p.traffic_light,
    -- Percentage completion
    ROUND(p.cumulative_plan, 2)     AS pct_plan,
    ROUND(p.cumulative_recovery, 2) AS pct_recovery,
    ROUND(p.cumulative_actual, 2)   AS pct_actual,
    -- Schedule gap
    ROUND(p.cumulative_actual - p.cumulative_plan, 2) AS schedule_gap,
    ROUND(p.cumulative_actual - p.cumulative_recovery, 2) AS recovery_gap
FROM epc_dw.fact_progress p
JOIN epc_dw.dim_project dp ON p.project_id = dp.project_id
JOIN epc_dw.dim_discipline dd ON p.discipline_id = dd.discipline_id
JOIN epc_dw.dim_calendar c ON p.date_id = c.date_id
ORDER BY dp.project_name, dd.sort_order, c.date;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vw_scurve_pk
    ON epc_dw.vw_scurve (project_id, discipline_id, date_id);

COMMENT ON MATERIALIZED VIEW epc_dw.vw_scurve IS
    'S-Curve data with baseline, recovery, and actual cumulative progress for Power BI';

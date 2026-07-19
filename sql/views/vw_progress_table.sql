-- Materialized View: Full Progress Table for Grafana Dashboard
-- Pre-computes 16 columns including Previous Week values via LAG()

DROP MATERIALIZED VIEW IF EXISTS epc_dw.vw_progress_table CASCADE;

CREATE MATERIALIZED VIEW epc_dw.vw_progress_table AS
WITH base AS (
    SELECT
        fp.project_id,
        fp.discipline_id,
        fp.date_id,
        fp.report_week,
        fp.report_year,
        fp.weight_factor,
        fp.plan,
        fp.recovery,
        fp.actual,
        fp.variance,
        fp.cumulative_plan,
        fp.cumulative_recovery,
        fp.cumulative_actual,
        fp.cumulative_variance,
        fp.spi,
        dd.discipline_name,
        dd.sort_order,
        c.date
    FROM epc_dw.fact_progress fp
    JOIN epc_dw.dim_discipline dd ON fp.discipline_id = dd.discipline_id
    JOIN epc_dw.dim_calendar c ON fp.date_id = c.date_id
),
with_prev AS (
    SELECT
        *,
        LAG(plan)              OVER w AS prev_plan,
        LAG(recovery)          OVER w AS prev_recovery,
        LAG(actual)            OVER w AS prev_actual,
        LAG(variance)          OVER w AS prev_variance,
        LAG(cumulative_plan)   OVER w AS prev_cumulative_plan,
        LAG(cumulative_recovery) OVER w AS prev_cumulative_recovery,
        LAG(cumulative_actual) OVER w AS prev_cumulative_actual,
        LAG(cumulative_variance) OVER w AS prev_cumulative_variance,
        LAG(spi)               OVER w AS prev_spi
    FROM base
    WINDOW w AS (PARTITION BY project_id, discipline_id ORDER BY date)
)
SELECT
    ROW_NUMBER() OVER (
        PARTITION BY project_id, report_year, report_week
        ORDER BY sort_order
    ) AS "No",
    discipline_name AS "Description",
    weight_factor AS "Weight Factor",
    COALESCE(prev_plan, 0)              AS "Previous Plan",
    COALESCE(prev_recovery, 0)          AS "Previous Recovery",
    COALESCE(prev_actual, 0)            AS "Previous Actual",
    COALESCE(prev_variance, 0)          AS "Previous Variance",
    plan                                 AS "This Week Plan",
    recovery                             AS "This Week Recovery",
    actual                               AS "This Week Actual",
    variance                             AS "This Week Variance",
    cumulative_plan                      AS "Cumulative Plan",
    cumulative_recovery                  AS "Cumulative Recovery",
    cumulative_actual                    AS "Cumulative Actual",
    cumulative_variance                  AS "Cumulative Variance",
    spi                                  AS "SPI",
    -- SPI-based status
    CASE WHEN spi > 1 THEN 'Ahead'
         WHEN spi = 1 THEN 'On Track'
         WHEN spi < 1 THEN 'Delay'
         ELSE '-'
    END                                  AS "Status",
    -- Traffic light rules (on variance):
    -- Red if cumulative_actual < cumulative_recovery, else Green
    CASE WHEN COALESCE(prev_cumulative_actual, 0) < COALESCE(prev_cumulative_recovery, 0)
         THEN 'Red' ELSE 'Green' END    AS "Prev Variance Light",
    CASE WHEN cumulative_actual < cumulative_recovery
         THEN 'Red' ELSE 'Green' END    AS "This Week Variance Light",
    CASE WHEN cumulative_actual < cumulative_recovery
         THEN 'Red' ELSE 'Green' END    AS "Cum Variance Light",
    project_id,
    report_week,
    report_year,
    date,
    discipline_name AS _discipline_name
FROM with_prev
ORDER BY project_id, date, sort_order;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vw_progress_table_pk
    ON epc_dw.vw_progress_table (project_id, report_week, report_year, "No");

COMMENT ON MATERIALIZED VIEW epc_dw.vw_progress_table IS
    '16-column progress table with Previous week LAG() for Grafana dashboard';

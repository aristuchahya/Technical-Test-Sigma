-- Regular Views wrapping Materialized Views (for Power BI compatibility)
-- Power BI PostgreSQL connector does NOT show materialized views.
-- These regular views are visible in Power BI Navigator and auto-created by the ETL loader.

CREATE OR REPLACE VIEW epc_dw.vw_pbi_progress_table AS
SELECT * FROM epc_dw.vw_progress_table;

CREATE OR REPLACE VIEW epc_dw.vw_pbi_dashboard AS
SELECT * FROM epc_dw.vw_progress_dashboard;

CREATE OR REPLACE VIEW epc_dw.vw_pbi_spi AS
SELECT * FROM epc_dw.vw_spi;

CREATE OR REPLACE VIEW epc_dw.vw_pbi_scurve AS
SELECT * FROM epc_dw.vw_scurve;

COMMENT ON VIEW epc_dw.vw_pbi_progress_table IS 'Power BI wrapper — 16-col progress table with Status and traffic lights';
COMMENT ON VIEW epc_dw.vw_pbi_dashboard      IS 'Power BI wrapper — denormalized progress dashboard';
COMMENT ON VIEW epc_dw.vw_pbi_spi            IS 'Power BI wrapper — SPI with week-over-week trend';
COMMENT ON VIEW epc_dw.vw_pbi_scurve         IS 'Power BI wrapper — cumulative S-Curve data';

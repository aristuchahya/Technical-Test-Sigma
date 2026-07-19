# Data Dictionary

## Fact Table: `epc_dw.fact_progress`

Weekly project progress measurements at the project × discipline × week grain.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| progress_id | SERIAL | Surrogate primary key | 10001 |
| project_id | INT FK | Reference to dim_project | 1 |
| discipline_id | INT FK | Reference to dim_discipline | 2 |
| date_id | INT FK | Reference to dim_calendar | 20240108 |
| report_week | INT | ISO week number (1-53) | 2 |
| report_year | INT | Report year | 2024 |
| weight_factor | DECIMAL(5,4) | Discipline weight (0-1) | 0.3000 |
| plan | DECIMAL(8,4) | Planned progress this week (%) | 10.50 |
| recovery | DECIMAL(8,4) | Recovery plan progress this week (%) | 10.00 |
| actual | DECIMAL(8,4) | Actual progress this week (%) | 11.00 |
| variance | DECIMAL(8,4) | Weekly variance = actual - plan | 0.50 |
| cumulative_plan | DECIMAL(8,4) | Cumulative planned progress (%) | 25.30 |
| cumulative_recovery | DECIMAL(8,4) | Cumulative recovery progress (%) | 24.80 |
| cumulative_actual | DECIMAL(8,4) | Cumulative actual progress (%) | 26.10 |
| cumulative_variance | DECIMAL(8,4) | Cumulative variance = cum_actual - cum_plan | 0.80 |
| spi | DECIMAL(8,4) | Schedule Performance Index = actual / plan | 1.05 |
| traffic_light | VARCHAR(10) | Green/Yellow/Red indicator (computed in ETL) | Green |
| status | VARCHAR(20) | Ahead/On Track/Delay based on SPI | Ahead |
| created_at | TIMESTAMP | Record creation timestamp | 2024-01-08 06:05:00 |
| updated_at | TIMESTAMP | Last update timestamp | 2024-01-08 06:05:00 |

### Unique Constraint

`(project_id, discipline_id, report_week, report_year)` — prevents duplicate progress entries.

### UPSERT Strategy

Load uses raw SQL with `ON CONFLICT ... DO UPDATE` and **SAVEPOINT per record** (`session.begin_nested()`). If a record fails (e.g., missing FK), only that savepoint rolls back — the rest of the batch continues.

---

## Dimension: `epc_dw.dim_project`

| Column | Type | Description |
|--------|------|-------------|
| project_id | SERIAL PK | Surrogate key |
| project_name | VARCHAR(255) | Full project name |
| project_code | VARCHAR(50) UNIQUE | Short project code |
| contractor | VARCHAR(255) | Main contractor |
| owner | VARCHAR(255) | Project owner/client |
| location | VARCHAR(255) | Project location |
| start_date | DATE | Project start date |
| end_date | DATE | Planned end date |
| status | VARCHAR(50) | Active/Completed/On Hold |

---

## Dimension: `epc_dw.dim_discipline`

| Column | Type | Description |
|--------|------|-------------|
| discipline_id | SERIAL PK | Surrogate key |
| discipline_name | VARCHAR(100) UNIQUE | Full name |
| discipline_code | VARCHAR(20) UNIQUE | Short code |
| category | VARCHAR(50) | Technical/Summary |
| sort_order | INT | Display order |

**Seed Values:**

| discipline_code | discipline_name | sort_order | category |
|----------------|-----------------|------------|----------|
| ENG | Engineering | 1 | Technical |
| PROC | Procurement | 2 | Technical |
| CONST | Construction | 3 | Technical |
| COMM | Commissioning | 4 | Technical |
| OVER | Overall | 5 | Summary |

---

## Dimension: `epc_dw.dim_calendar`

| Column | Type | Description |
|--------|------|-------------|
| date_id | SERIAL PK | Surrogate key |
| date | DATE UNIQUE | Calendar date |
| week | INT | ISO week (1-53) |
| week_label | VARCHAR(20) | W01, W02, ... |
| month | INT | Month number (1-12) |
| month_name | VARCHAR(20) | January, ... |
| quarter | INT | Quarter (1-4) |
| quarter_label | VARCHAR(10) | Q1, Q2, Q3, Q4 |
| year | INT | Calendar year |
| day_of_week | INT | 0=Sun, 6=Sat |
| is_weekend | BOOLEAN | Weekend flag |
| fiscal_year | INT | Fiscal year (optional) |

Pre-seeded from 2023-01-01 to 2035-12-31 (~4,749 rows).

---

## Materialized Views

### `vw_progress_table` — **Primary Dashboard Source**

16-column progress table with Previous week values computed via `LAG()` window function. This is the primary source for the Grafana Overall Progress Table panel.

| Column | Type | Source |
|--------|------|--------|
| No | BIGINT | `ROW_NUMBER()` per project/week/year ordered by sort_order |
| Description | VARCHAR | `discipline_name` |
| Weight Factor | DECIMAL | `weight_factor` |
| Previous Plan | DECIMAL | `LAG(plan)` over (project, discipline, date) |
| Previous Recovery | DECIMAL | `LAG(recovery)` |
| Previous Actual | DECIMAL | `LAG(actual)` |
| Previous Variance | DECIMAL | `LAG(variance)` |
| This Week Plan | DECIMAL | `plan` |
| This Week Recovery | DECIMAL | `recovery` |
| This Week Actual | DECIMAL | `actual` |
| This Week Variance | DECIMAL | `variance` |
| Cumulative Plan | DECIMAL | `cumulative_plan` |
| Cumulative Recovery | DECIMAL | `cumulative_recovery` |
| Cumulative Actual | DECIMAL | `cumulative_actual` |
| Cumulative Variance | DECIMAL | `cumulative_variance` |
| SPI | DECIMAL | `spi` |
| Status | VARCHAR | SPI-based: >1 Ahead, =1 On Track, <1 Delay |
| 🚦Prev | VARCHAR | Traffic light: `prev_cum_actual < prev_cum_recovery → Red else Green` |
| 🚦Week | VARCHAR | Traffic light: `cum_actual < cum_recovery → Red else Green` |
| 🚦Cum | VARCHAR | Traffic light: `cum_actual < cum_recovery → Red else Green` |

### `vw_progress_dashboard`

Fully denormalized view joining fact_progress with all dimensions. Includes calculated `traffic_light` and `status` columns. Used as fallback for Grafana dashboard queries.

### `vw_spi`

SPI summary with week-over-week trend via `LAG()` window function. Includes `previous_spi` and `spi_change` columns.

### `vw_scurve`

S-Curve data with cumulative baseline, recovery, and actual progress. Includes `schedule_gap` (cum_actual - cum_plan) and `recovery_gap` (cum_actual - cum_recovery) calculations.

---

## KPI Formulas

| KPI | Formula | Source Discipline |
|-----|---------|-------------------|
| Weekly Variance | `actual - plan` | OVERALL (weighted aggregate) |
| Cumulative Variance | `cumulative_actual - cumulative_plan` | OVERALL |
| SPI | `actual / plan` | Per discipline |
| SPI Status | SPI > 1 → Ahead, = 1 → On Track, < 1 → Delay | Per discipline |
| Traffic Light | `cumulative_actual < cumulative_recovery → Red` | Per discipline |
|  | `cumulative_actual >= cumulative_recovery → Green` | |
| Weighted Overall | `Σ(actual × weight) / Σ(weight)` | All disciplines |

> **Note on KPI queries**: Dashboard KPI stat panels use the **OVERALL** discipline (`discipline_code = 'OVER'`), which is the pre-computed weighted aggregate progress across all disciplines. This avoids double-counting that would occur if summing individual discipline values.

# Weekly Progress & S-Curve Monitoring Dashboard — Architecture

## Overview

The Weekly Progress Monitoring system is an ETL pipeline that ingests project progress data from multiple sources (Excel, Primavera P6, SAP, Microsoft Project), transforms it using Python/Pandas, and loads it into a PostgreSQL Data Warehouse for visualization in **Grafana**.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      SOURCE LAYER                            │
│  ┌──────────┐  ┌──────────────┐  ┌─────┐  ┌──────────────┐  │
│  │  Excel   │  │ Primavera P6 │  │ SAP │  │ MS Project   │  │
│  └────┬─────┘  └──────┬───────┘  └──┬──┘  └──────┬───────┘  │
└───────┼────────────────┼────────────┼─────────────┼──────────┘
        │                │            │             │
        ▼                ▼            ▼             ▼
┌─────────────────────────────────────────────────────────────┐
│                   ORCHESTRATION LAYER                        │
│              Apache Airflow (Scheduler)                      │
│              - Weekly DAG execution                          │
│              - Retry & error handling                        │
│              - Email alerting                                │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    EXTRACTION LAYER                          │
│              Python (pandas, openpyxl)                       │
│  - Parse wide-format Excel (BASELINE/RECOVERY/ACTUAL rows)   │
│  - Cumulative → weekly diff via groupby.diff()               │
│  - Connect to SAP (future)                                   │
│  - Connect to P6 API (future)                                │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   TRANSFORM LAYER                            │
│              Python (pandas, pydantic)                       │
│                                                              │
│  ┌──────────┐  ┌─────────┐  ┌──────────┐  ┌────────────┐   │
│  │Validate  │─▶│ Clean   │─▶│Variance  │─▶│   SPI      │   │
│  └──────────┘  └─────────┘  └──────────┘  └────────────┘   │
│                                                   │         │
│                     ┌─────────────────────────────┘         │
│                     ▼                                       │
│              ┌────────────┐                                 │
│              │ Cumulative │                                 │
│              └────────────┘                                 │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                     STORAGE LAYER                            │
│              PostgreSQL 16 (Data Warehouse)                  │
│                                                              │
│  ┌─────────────┐  ┌────────────┐  ┌──────────────────────┐  │
│  │ dim_project │  │dim_discipline│ │   dim_calendar       │  │
│  └─────────────┘  └────────────┘  └──────────────────────┘  │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                  fact_progress                       │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    SEMANTIC LAYER                            │
│              Materialized Views                              │
│  - vw_progress_table (16-col + Status + traffic lights)      │
│  - vw_progress_dashboard (denormalized)                      │
│  - vw_spi (SPI + week-over-week trend)                       │
│  - vw_scurve (cumulative curves)                             │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                  DASHBOARD LAYER                             │
│              Grafana 11                                      │
│                                                              │
│  Section 1: Overall Progress Table (16 columns)              │
│     No | Desc | WF | Previous(4) | This Week(4) |           │
│     Cumulative(4) | SPI | Status | 🚦(3)                    │
│                                                              │
│  Section 2: KPI Cards                                        │
│     Left — This Week: Actual, Plan, Variance                 │
│     Right — Cumulative: Actual, Plan, Variance               │
│                                                              │
│  Section 3: S-Curve + SPI Stat                               │
│     Baseline Plan (dashed) / Recovery (dotted) / Actual      │
│                                                              │
│  Section 4: SPI Trend by Discipline                          │
│     Red/Yellow/Green threshold zones                         │
│                                                              │
│  Global Filters: Project, Discipline, Month, Week, Year      │
└─────────────────────────────────────────────────────────────┘
```

## Key Design Decisions

### 1. Star Schema

- **Fact Table**: `fact_progress` — weekly progress records with measures
- **Dimensions**: Project, Discipline, Calendar
- Rationale: Optimized for analytical queries, easy to understand for BI/Grafana

### 2. Materialized Views

Four materialized views pre-compute expensive joins/aggregations for dashboard performance:

| View | Purpose | Key Features |
|------|---------|-------------|
| `vw_progress_table` | 16-column progress table | `LAG()` for Previous columns, SPI-based Status, traffic lights |
| `vw_progress_dashboard` | Denormalized progress | All dimensions joined, calculated traffic light & status |
| `vw_spi` | SPI with trend | `LAG()` for week-over-week SPI change |
| `vw_scurve` | Cumulative curves | Baseline, recovery, actual + schedule/recovery gaps |

### 3. Incremental Loading with SAVEPOINT

- Raw SQL UPSERT with `ON CONFLICT DO UPDATE` on unique constraint
- **SAVEPOINT per record** (`session.begin_nested()`) — one failed record doesn't abort the entire transaction
- Foreign key resolution: `project_code→project_id`, `discipline→discipline_id`, `date→date_id` resolved at load time
- Unique constraint on `(project_id, discipline_id, report_week, report_year)`

### 4. Excel Parsing Strategy

- Source Excel uses a **wide presentation layout**: BASELINE PLAN / RECOVERY / ACTUAL rows per discipline (A-E)
- Values are **cumulative** — extracted, then differenced via `groupby().diff()` to get weekly values
- All three metrics pivoted into one row per week per discipline

### 5. Grafana Provisioning

- **Datasource**: Auto-provisioned PostgreSQL connection via `grafana/provisioning/datasources/`
- **Dashboards**: Auto-loaded from `grafana/dashboards/` via file provider
- **Variables**: Template variables for Project, Discipline, Month, Week, Year filtering
- **Auto-refresh**: Dashboard set to 5-minute interval; views refreshed after each ETL run

## Tech Stack

| Layer | Technology | Justification |
|-------|-----------|---------------|
| Scheduler | Apache Airflow 2.9 | Industry standard for ETL orchestration |
| ETL | Python 3.13+ | Rich ecosystem (pandas, sqlalchemy, openpyxl) |
| Validation | Pydantic | Schema validation with clear error messages |
| Database | PostgreSQL 16 | Robust, supports materialized views |
| Dashboard | Grafana 11 | Open-source, native PostgreSQL, provisioning-as-code |
| Container | Docker Compose | Reproducible local dev environment |
| CI/CD | GitHub Actions | Automated testing and deployment |
| Package Manager | uv | Fast Python package management |

## Data Flow Sequence

```
1. Airflow triggers DAG every Monday 06:00 UTC
2. Extract: Parse wide-format Excel → pivot BASELINE/RECOVERY/ACTUAL → diff cumulative to weekly
3. Validate: Check required columns, nulls, duplicates, value ranges
4. Clean: Standardize formats, uppercase, fill defaults
5. Calculate Variance: Weekly variance = Actual - Plan
6. Calculate SPI: SPI = Actual / Plan; assign Status (Ahead/On Track/Delay)
7. Calculate Cumulative: Running totals per project/discipline
8. Load: Resolve FKs → UPSERT with SAVEPOINT per record → PostgreSQL fact_progress
9. Refresh: CONCURRENTLY refresh all materialized views
10. Grafana auto-refreshes from views (5-min interval)
```

## Grafana Dashboard Components

| Section | Panel | Type | Description |
|---------|-------|------|-------------|
| — | Global Filters | Variables | Project, Discipline, Month, Week, Year |
| 1 | Overall Progress Table | Table | 16 columns + Status + 3 traffic light indicators per row |
| 2 | Weekly KPI (Left) | 3 Stat panels | Actual, Plan, Variance — from OVERALL discipline |
| 2 | Cumulative KPI (Right) | 3 Stat panels | Cum Actual, Cum Plan, Variance — from OVERALL discipline |
| 3 | SPI Indicator | Stat | SPI value with Ahead/On Track/Delay color |
| 3 | S-Curve Chart | Time Series | Baseline Plan (dashed blue), Recovery (dotted orange), Actual (solid green) |
| 4 | SPI Trend | Time Series | SPI by discipline with red/yellow/green threshold zones |

### KPI Calculation

All KPI stat panels query the **OVERALL** discipline (weighted aggregate), not the sum of individual disciplines. The OVERALL discipline is pre-computed during Excel extraction as the weighted sum across Engineering, Procurement, Construction, and Commissioning.

### Status & Traffic Light Rules

| Indicator | Rule | Values |
|-----------|------|--------|
| **Status** | Based on SPI | SPI > 1 → Ahead, SPI = 1 → On Track, SPI < 1 → Delay |
| **Traffic Light (Variance)** | Cumulative actual vs recovery | `cumulative_actual < cumulative_recovery` → Red, else Green |
| **Variance background** | Weekly/Cumulative variance | variance < 0 → Red (behind), variance ≥ 0 → Green (on/ahead) |

## Access

| Service | URL | Credentials |
|---------|-----|-------------|
| Grafana | http://localhost:3000 | admin / admin |
| Airflow | http://localhost:8080 | airflow / airflow |
| PostgreSQL | localhost:5434 | etl_user / changeme |

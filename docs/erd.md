# Entity Relationship Diagram (ERD)

## Star Schema

```
┌──────────────────────────────────┐
│         dim_project              │
├──────────────────────────────────┤
│ PK │ project_id     SERIAL       │
│    │ project_name   VARCHAR(255) │
│ UK │ project_code   VARCHAR(50)  │
│    │ contractor     VARCHAR(255) │
│    │ owner          VARCHAR(255) │
│    │ location       VARCHAR(255) │
│    │ start_date     DATE         │
│    │ end_date       DATE         │
│    │ status         VARCHAR(50)  │
│    │ created_at     TIMESTAMP    │
│    │ updated_at     TIMESTAMP    │
└────────────┬─────────────────────┘
             │ 1
             │
             │
             │ *
┌────────────▼─────────────────────┐
│         fact_progress            │
├──────────────────────────────────┤
│ PK │ progress_id       SERIAL    │
│ FK │ project_id        INT       │──┐
│ FK │ discipline_id     INT       │──┼──┐
│ FK │ date_id           INT       │──┼──┼──┐
│    │ report_week       INT       │  │  │  │
│    │ report_year       INT       │  │  │  │
│    │ weight_factor     DECIMAL   │  │  │  │
│    │ plan              DECIMAL   │  │  │  │
│    │ recovery          DECIMAL   │  │  │  │
│    │ actual            DECIMAL   │  │  │  │
│    │ variance          DECIMAL   │  │  │  │
│    │ cumulative_plan   DECIMAL   │  │  │  │
│    │ cumulative_recovery DECIMAL │  │  │  │
│    │ cumulative_actual DECIMAL   │  │  │  │
│    │ cumulative_variance DECIMAL │  │  │  │
│    │ spi               DECIMAL   │  │  │  │
│    │ traffic_light     VARCHAR   │  │  │  │
│    │ status            VARCHAR   │  │  │  │
│    │ created_at        TIMESTAMP │  │  │  │
│    │ updated_at        TIMESTAMP │  │  │  │
│    │                             │  │  │  │
│ UK │ (project_id,                │  │  │  │
│    │  discipline_id,             │  │  │  │
│    │  report_week,               │  │  │  │
│    │  report_year)               │  │  │  │
└────┬──────────────────┬──────────┘  │  │  │
     │                  │             │  │  │
     │ *                │ *           │  │  │
     │                  │             │  │  │
     ▼                  ▼             │  │  │
┌──────────────┐  ┌──────────────┐    │  │  │
│dim_discipline│  │ dim_calendar │    │  │  │
├──────────────┤  ├──────────────┤    │  │  │
│ PK │ disc_id │  │ PK │ date_id │ ◄──┘  │  │
│ UK │ disc_name│ │ UK │ date    │       │  │
│ UK │ disc_code│ │    │ week    │       │  │
│    │ category │  │    │ month   │       │  │
│    │sort_order│  │    │ quarter │       │  │
└──────────────┘  │    │ year    │       │  │
                  └──────────────┘       │  │
                                         │  │
                  ┌──────────────────────┘  │
                  │                         │
                  └─────────────────────────┘
```

## Relationships

| From | To | Cardinality | Description |
|------|-----|-------------|-------------|
| dim_project | fact_progress | 1 : * | One project has many weekly progress records |
| dim_discipline | fact_progress | 1 : * | One discipline has many progress records |
| dim_calendar | fact_progress | 1 : * | One date has many progress records |

## Indexes

| Table | Index | Columns | Purpose |
|-------|-------|---------|---------|
| fact_progress | idx_fact_progress_project | project_id | Filter by project |
| fact_progress | idx_fact_progress_discipline | discipline_id | Filter by discipline |
| fact_progress | idx_fact_progress_date | date_id | Filter by date |
| fact_progress | idx_fact_progress_week | report_week, report_year | Filter by week range |
| fact_progress | idx_fact_progress_spi | spi | Filter by SPI threshold |
| fact_progress | idx_fact_progress_traffic | traffic_light | Filter by traffic light |
| fact_progress | uq_progress | (project_id, discipline_id, report_week, report_year) | Upsert constraint |

## Star Schema Design

This is a classic **star schema** design:
- **Fact table** at the center: `fact_progress` (additive measures)
- **Dimension tables** radiating outward: project, discipline, calendar
- Optimized for OLAP queries and Grafana dashboard consumption
- Each dimension has a surrogate `SERIAL` primary key
- Fact table references dimensions via foreign keys
- UPSERT via `ON CONFLICT ... DO UPDATE` with SAVEPOINT per record

## Materialized Views (Derived Layer)

```
fact_progress + dim_project + dim_discipline + dim_calendar
                              │
          ┌───────────────────┼───────────────────────┐
          ▼                   ▼                       ▼
  vw_progress_table    vw_progress_dashboard    vw_spi
  (16-col + Status     (denormalized)           (SPI + trend)
   + traffic lights)
                              │
                              ▼
                         vw_scurve
                    (cumulative curves:
                    baseline/recovery/actual)
```

### View Purposes

| View | Purpose | Key Features |
|------|---------|-------------|
| `vw_progress_table` | Primary dashboard table source | 16 columns, `LAG()` for Previous week, SPI Status, 3 traffic light columns |
| `vw_progress_dashboard` | Denormalized query source | All dimensions pre-joined, calculated fields |
| `vw_spi` | SPI trend analysis | `LAG()` for previous SPI, `spi_change` column |
| `vw_scurve` | S-Curve visualization | `schedule_gap`, `recovery_gap` metrics |

Views are refreshed via `REFRESH MATERIALIZED VIEW` after each ETL load (falls back from CONCURRENTLY to non-concurrent if unique index is missing).

## Load Strategy

Records are loaded via raw SQL UPSERT with **SAVEPOINT isolation**:

```
for each record:
    BEGIN SAVEPOINT
    INSERT ... ON CONFLICT DO UPDATE
    if success → COMMIT SAVEPOINT
    if error   → ROLLBACK SAVEPOINT (skip record, continue)
```

Foreign keys (`project_code→project_id`, `discipline_name→discipline_id`, `date→date_id`) are resolved at load time by querying the dimension tables.

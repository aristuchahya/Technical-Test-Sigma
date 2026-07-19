# Weekly Progress & S-Curve Monitoring Dashboard

**EPC Project Progress Monitoring — Data Pipeline & Dashboard**

Automated ETL pipeline untuk monitoring progres proyek EPC mingguan. Menggabungkan data dari Excel, Primavera P6, dan SAP ke dalam PostgreSQL Data Warehouse, ditampilkan melalui Grafana dashboard.

---

## 🏗️ Architecture

```
Excel / SAP / Primavera P6
        │
        ▼
  Apache Airflow (Orchestration)
        │
        ▼
  Python ETL Pipeline
  ├── Extract   (parse wide Excel → pivot → diff cumulative→weekly)
  ├── Validate  (pydantic)
  ├── Transform (SPI, Variance, Cumulative, Status, Traffic Light)
  └── Load      (PostgreSQL — raw SQL + SAVEPOINT per record)
        │
        ▼
  PostgreSQL Data Warehouse
  ├── fact_progress + dim_project / dim_discipline / dim_calendar
  └── 4 Materialized Views (vw_progress_table, vw_dashboard, vw_spi, vw_scurve)
        │
        ▼
  Grafana Dashboard
  ├── Section 1: Overall Progress Table (16 cols + Status + Traffic Lights)
  ├── Section 2: Weekly & Cumulative KPI Cards (from OVERALL discipline)
  ├── Section 3: S-Curve + SPI Indicator
  └── Section 4: SPI Trend by Discipline
```

## 📁 Project Structure

```
weekly-progress-dashboard/
├── app/                    # Core Python application
│   ├── models/             # SQLAlchemy ORM models
│   ├── services/           # Business logic (extract, transform, load)
│   ├── repositories/       # Data access layer
│   └── utils/              # Helpers, validators
├── configs/                # YAML configuration files
├── dags/                   # Apache Airflow DAGs
├── data/                   # Data directories (raw, staging, processed)
├── scripts/                # Standalone ETL scripts
│   ├── extract/            # Excel (wide-format parser), SAP, Primavera extractors
│   ├── transform/          # Validation, cleaning, SPI, variance, cumulative
│   ├── load/               # PostgreSQL loader (FK resolution + SAVEPOINT upsert)
│   └── pipeline.py         # End-to-end orchestrator
├── sql/                    # SQL scripts
│   ├── ddl/                # Table creation (fact + 3 dimensions)
│   └── views/              # 4 Materialized views
├── grafana/                # Grafana provisioning
│   ├── dashboards/         # Dashboard JSON definitions
│   └── provisioning/       # Datasource & dashboard providers
├── tests/                  # Unit tests (extract, transform, spi, variance, loader)
├── docs/                   # Documentation
├── docker-compose.yml      # PostgreSQL + Grafana + Airflow
├── pyproject.toml          # Python project config (uv)
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) — Python package manager
- Docker & Docker Compose

### Setup

```bash
# Clone repository
git clone <repo-url>
cd weekly-progress-dashboard

# Install uv (if not installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment & install dependencies
uv venv
source .venv/bin/activate
uv sync

# Start full stack (PostgreSQL + Grafana + Airflow)
docker compose up -d

# Seed dim_project (required for foreign key resolution)
docker compose exec postgres psql -U etl_user -d epc_dw \
  -c "INSERT INTO epc_dw.dim_project (project_name, project_code) VALUES ('Project A', 'PRJ-A');"

# Run ETL pipeline
uv run python scripts/pipeline.py

# Create materialized views (one-time)
uv run python -c "
from app.database import get_session
from sqlalchemy import text
with get_session() as s:
    for f in ['vw_progress_table','vw_progress_dashboard','vw_spi','vw_scurve']:
        with open(f'sql/views/{f}.sql') as fh:
            s.execute(text(fh.read())); s.commit()
"

# Grafana:  http://localhost:3000  (admin / admin)
# Airflow:  http://localhost:8080
# PostgreSQL: localhost:5434
```

## 📊 Key Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| Weekly Variance | Actual − Plan | Negative = behind plan this week |
| Cumulative Variance | ΣActual − ΣPlan | Negative = behind plan overall |
| SPI | Actual ÷ Plan | >1 Ahead, =1 On Track, <1 Delay |
| Status | SPI-based | `Ahead` / `On Track` / `Delay` |
| Traffic Light | `cumulative_actual < cumulative_recovery → Red` | Else Green |

## 🗓️ Airflow DAG

```
extract → validate → clean → calculate_variance → calculate_spi
         → calculate_cumulative → load_postgres → refresh_dashboard
```

- **Schedule**: Every Monday 06:00 UTC
- **DAG ID**: `weekly_progress_pipeline`

## 📊 Dashboard Layout

### Section 1: Overall Progress Table
16 columns per discipline breakdown:
`No | Description | Weight Factor | Previous (Plan, Recovery, Actual, Variance) | This Week (Plan, Recovery, Actual, Variance) | Cumulative (Plan, Recovery, Actual, Variance) | SPI | Status | 🚦(3)`

- **Status**: 🟢 Ahead / 🟡 On Track / 🔴 Delay (based on SPI)
- **Traffic Light**: 🔴 Red if `cumulative_actual < cumulative_recovery`, else 🟢 Green
- **Variance cells**: Red background if negative, Green if ≥ 0

### Section 2: KPI Cards
| This Week Progress (Left) | Cumulative Progress (Right) |
|---|---|
| Weekly Actual Progress | Actual Progress to Date |
| Weekly Planned Progress | Planned Progress to Date |
| Variance (Actual vs Plan) | Variance |

All KPI values use the **OVERALL** discipline (weighted aggregate).

### Section 3: S-Curve
- Baseline Plan (dashed blue), Recovery Plan (dotted orange), Actual Progress (solid green)
- **SPI value** displayed as stat card above the chart
- X-axis: Date | Y-axis: Progress (%)

### Section 4: SPI Trend
- SPI line chart per discipline with red/yellow/green threshold zones

### Global Filters (Slicers)
| Filter | Values |
|--------|--------|
| Project | dim_project list |
| Discipline | All / Engineering / Procurement / Construction / Commissioning |
| Month | 1-12 or All |
| Week | 1-53 (filtered by Year) |
| Year | Available years |

## 🧪 Testing

```bash
# Run all tests
uv run pytest -v

# With coverage
uv run pytest --cov=app --cov=scripts --cov-report=term-missing
```

## 📚 Documentation

- [Architecture](docs/architecture.md) — Full system design & design decisions
- [Data Dictionary](docs/data_dictionary.md) — Column-level documentation for all tables & views
- [Entity Relationship Diagram](docs/erd.md) — Star schema, indexes, view layer
- [Power BI Integration Guide](docs/power-bi-setup.md) — Step-by-step Power BI setup with SQL queries, DAX measures, and conditional formatting
- [API Reference](docs/api.md) — Future REST API specification

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Scheduler | Apache Airflow 2.9 |
| ETL | Python 3.13 + Pandas + openpyxl |
| Validation | Pydantic |
| Database | PostgreSQL 16 |
| Dashboard | Grafana 11 |
| Container | Docker Compose |
| Package Manager | uv |
| CI/CD | GitHub Actions |
| Logging | Loguru |

## 📝 License

Proprietary — Internal Use Only

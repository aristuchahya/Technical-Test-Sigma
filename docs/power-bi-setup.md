# Power BI Setup — Step by Step Commands

> Semua command dijalankan dari folder project `weekly-progress-dashboard/`

---

## Prasyarat

- [Power BI Desktop](https://www.microsoft.com/en-us/power-platform/products/power-bi/desktop) terinstall (Windows)
- [psqlODBC driver](https://www.postgresql.org/ftp/odbc/versions/ms/) — pilih versi x64 terbaru

---

## Step 1 — Install ODBC Driver (Windows)

Download dan install psqlODBC, lalu verifikasi:

```
# Buka PowerShell sebagai Administrator, jalankan:
Get-OdbcDriver | Where-Object { $_.Name -like "*PostgreSQL*" }
```

Output harus menampilkan `PostgreSQL Unicode`.

---

## Step 2 — Pastikan PostgreSQL Berjalan

```bash
# Di terminal Linux/WSL, dari folder project:
docker compose up -d postgres

# Verifikasi PostgreSQL siap:
docker compose ps
# => Container epc_postgres harus "healthy"

# Test koneksi database:
uv run python -c "
from app.database import get_session
from sqlalchemy import text
with get_session() as s:
    r = s.execute(text('SELECT 1'))
    print('PostgreSQL OK:', r.fetchone())
"
```

---

## Step 3 — Seed Database (Pertama Kali Saja)

```bash
# 1. Insert project (dim_project)
docker compose exec postgres psql -U etl_user -d epc_dw \
  -c "INSERT INTO epc_dw.dim_project (project_name, project_code) VALUES ('Project A', 'PRJ-A') ON CONFLICT DO NOTHING;"

# 2. Jalankan full ETL pipeline
uv run python scripts/pipeline.py

# 3. Buat materialized views (pertama kali)
uv run python -c "
from app.database import get_session
from sqlalchemy import text
with get_session() as s:
    for f in ['vw_progress_table', 'vw_progress_dashboard', 'vw_spi', 'vw_scurve', 'vw_pbi_wrappers']:
        path = f'sql/views/{f}.sql'
        with open(path) as fh:
            s.execute(text(fh.read()))
        s.commit()
        print(f'Created: {path}')
"

# 4. Verifikasi semua view tersedia
uv run python -c "
from app.database import get_session; from sqlalchemy import text
with get_session() as s:
    for t in ['table','view']:
        r = s.execute(text(f\"SELECT table_name FROM information_views.tables WHERE table_schema='epc_dw' AND table_type='{t}'\"))
    r = s.execute(text(\"SELECT table_name FROM information_schema.views WHERE table_schema='epc_dw' ORDER BY table_name\"))
    print('Views tersedia:')
    for row in r:
        cnt = s.execute(text(f'SELECT COUNT(*) FROM epc_dw.{row[0]}')).fetchone()[0]
        print(f'  epc_dw.{row[0]:30s} -> {cnt} rows')
    r2 = s.execute(text(\"SELECT tablename FROM pg_tables WHERE schemaname='epc_dw' ORDER BY tablename\"))
    print()
    print('Tables tersedia:')
    for row in r2:
        cnt = s.execute(text(f'SELECT COUNT(*) FROM epc_dw.{row[0]}')).fetchone()[0]
        print(f'  epc_dw.{row[0]:30s} -> {cnt} rows')
"
```

---

## Step 4 — Connect Power BI ke PostgreSQL

1. Buka **Power BI Desktop** (Windows)
2. Klik **Get Data** → **Database** → **PostgreSQL database**
3. Isi:

   | Field | Value |
   |-------|-------|
   | Server | `localhost:5434` |
   | Database | `epc_dw` |

4. Pilih tab **Database** → isi:

   ```
   User name: etl_user
   Password: changeme
   ```

5. Klik **OK**

6. Di Navigator, ceklist **4 views** dengan prefix `vw_pbi_*`:

   ```
   ✅ epc_dw.vw_pbi_progress_table
   ✅ epc_dw.vw_pbi_dashboard
   ✅ epc_dw.vw_pbi_spi
   ✅ epc_dw.vw_pbi_scurve
   ```

   Serta **4 dimension tables**:

   ```
   ✅ epc_dw.dim_project
   ✅ epc_dw.dim_discipline
   ✅ epc_dw.dim_calendar
   ✅ epc_dw.fact_progress
   ```

7. Klik **Load**

> ⚠️ Jika `vw_pbi_*` tidak muncul, jalankan ulang Step 3 command #4 untuk membuat ulang PBI wrapper views.

---

## Step 5 — Relationships (Auto-detected)

Power BI biasanya auto-detect relationships. Verifikasi di **Model View**:

```
dim_project[project_id]    ──► fact_progress[project_id]
dim_discipline[discipline_id] ──► fact_progress[discipline_id]
dim_calendar[date_id]       ──► fact_progress[date_id]
```

Jika belum ada, buat manual di Model View → drag kolom FK ke kolom PK.

---

## Step 6 — Buat DAX Measures

Di **Model View**, klik kanan `fact_progress` → **New Measure**, lalu copy-paste satu per satu:

```dax
-- === KPI — Weekly ===
Weekly Actual = 
CALCULATE(
    SUM(fact_progress[actual]),
    dim_discipline[discipline_code] = "OVER"
)

Weekly Plan = 
CALCULATE(
    SUM(fact_progress[plan]),
    dim_discipline[discipline_code] = "OVER"
)

Weekly Variance = 
CALCULATE(
    SUM(fact_progress[variance]),
    dim_discipline[discipline_code] = "OVER"
)

-- === KPI — Cumulative ===
Cumulative Actual = 
CALCULATE(
    SUM(fact_progress[cumulative_actual]),
    dim_discipline[discipline_code] = "OVER"
)

Cumulative Plan = 
CALCULATE(
    SUM(fact_progress[cumulative_plan]),
    dim_discipline[discipline_code] = "OVER"
)

Cumulative Variance = 
CALCULATE(
    SUM(fact_progress[cumulative_variance]),
    dim_discipline[discipline_code] = "OVER"
)

-- === SPI ===
SPI Value = 
DIVIDE(
    SUM(fact_progress[actual]),
    SUM(fact_progress[plan]),
    0
)

-- === SPI Status ===
SPI Status = 
SWITCH(
    TRUE(),
    [SPI Value] > 1, "Ahead",
    [SPI Value] = 1, "On Track",
    [SPI Value] < 1, "Delay",
    "-"
)

-- === Traffic Light ===
Traffic Light = 
IF(
    SUM(fact_progress[cumulative_actual]) < SUM(fact_progress[cumulative_recovery]),
    "Red",
    "Green"
)
```

---

## Step 7 — Buat Dashboard Layout

### 7A. Slicers (Global Filters)

Tambah **5 slicer visuals** di baris paling atas halaman:

| Slicer | Field |
|--------|-------|
| Project | `dim_project[project_name]` |
| Discipline | `dim_discipline[discipline_name]` |
| Month | `dim_calendar[month_name]` |
| Week | `dim_calendar[week_label]` |
| Year | `dim_calendar[year]` |

Format: dropdown, single-select.

> Agar slicer berlaku ke semua visual: **Format** → **Edit Interactions** → pilih icon filter untuk setiap visual.

---

### 7B. Overall Progress Table (16 Kolom)

1. Tambah **Table** visual
2. Columns (drag dari `vw_pbi_progress_table`):

   ```
   No, Description, Weight Factor,
   Previous Plan, Previous Recovery, Previous Actual, Previous Variance,
   This Week Plan, This Week Recovery, This Week Actual, This Week Variance,
   Cumulative Plan, Cumulative Recovery, Cumulative Actual, Cumulative Variance,
   SPI, Status,
   Prev Variance Light, This Week Variance Light, Cum Variance Light
   ```

3. **Conditional Formatting — Status column:**

   Pilih visual → **Format** → **Cell elements** → pilih kolom `Status` → **Background color** → fx:

   | Value | Color |
   |-------|-------|
   | `"Ahead"` | `#44BB44` |
   | `"On Track"` | `#FFCC00` |
   | `"Delay"` | `#FF4444` |

4. **Conditional Formatting — SPI column:**

   Background color → fx → Rules based on field `SPI`:

   | Threshold | Color |
   |-----------|-------|
   | Min → 0.99 | `#FF4444` |
   | 0.99 → 1.01 | `#FFCC00` |
   | 1.01 → Max | `#44BB44` |

5. **Conditional Formatting — Variance columns (Previous, This Week, Cumulative):**

   Background color → fx → Format by **Field value** → pilih field `Traffic Light`:

   | Value | Color |
   |-------|-------|
   | `"Red"` | `#FF4444` |
   | `"Green"` | `#44BB44` |

---

### 7C. KPI Cards — This Week Progress (Kiri)

Tambah 3 **Card** visuals:

| Card | Field (Measure) | Label |
|------|-----------------|-------|
| Card 1 | `Weekly Actual` | Weekly Actual Progress |
| Card 2 | `Weekly Plan` | Weekly Planned Progress |
| Card 3 | `Weekly Variance` | Variance (Actual vs Plan) |

Format Card:
- **Format** → **Data label** → Display units: `None`, Decimal places: `4`
- Format as **Percentage** (klik measure di Data pane → Measure tools → Format → Percentage)

---

### 7D. KPI Cards — Cumulative Progress (Kanan)

Tambah 3 **Card** visuals:

| Card | Field (Measure) | Label |
|------|-----------------|-------|
| Card 4 | `Cumulative Actual` | Actual Progress to Date |
| Card 5 | `Cumulative Plan` | Planned Progress to Date |
| Card 6 | `Cumulative Variance` | Variance |

Layout: 3 Cards kiri (Weekly) + 3 Cards kanan (Cumulative) dalam satu baris.

---

### 7E. S-Curve Chart

1. Tambah **Line chart** visual
2. **X-axis**: `vw_pbi_scurve[Date]`
3. **Y-axis**: `vw_pbi_scurve[Baseline Plan]`, `vw_pbi_scurve[Recovery Plan]`, `vw_pbi_scurve[Actual Progress]`
4. Format:
   - **Y-axis** → Display units → Percentage (0-100%)
   - **Lines** → klik masing-masing line di Format pane:
     - Baseline Plan: warna `#1F78B4`, dashed
     - Recovery Plan: warna `#FF7F00`, dotted
     - Actual Progress: warna `#33A02C`, solid, line width 3

---

### 7F. SPI Indicator (Card di samping S-Curve)

Tambah **Card** visual di pojok kiri atas S-Curve:

| Field | Format |
|-------|--------|
| `SPI Value` | Decimal: 2 |

Conditional formatting: **Background color** → fx → Rules:

| Threshold | Color |
|-----------|-------|
| 0 → 0.99 | `#FF4444` |
| 0.99 → 1.01 | `#FFCC00` |
| 1.01 → Max | `#44BB44` |

---

### 7G. SPI Trend Chart (Opsional)

1. Tambah **Line chart** visual
2. **X-axis**: `vw_pbi_spi[time]`
3. **Y-axis**: `vw_pbi_spi[value]`
4. **Legend**: metric (discipline name)
5. Analytics pane → **Constant line** → Y = 1.0, label "On Track"

---

## Step 8 — Format Akhir

1. **Resize** semua visual sesuai layout:

   ```
   ┌──────────────────────────────────────────────────────────┐
   │  [Project ▼] [Discipline ▼] [Month ▼] [Week ▼] [Year ▼] │
   ├──────────────────────────────────────────────────────────┤
   │               OVERALL PROGRESS TABLE (16+ kolom)         │
   ├──────────────────────┬───────────────────────────────────┤
   │  THIS WEEK KPI       │    CUMULATIVE KPI                 │
   │  [Card] [Card] [Card]│    [Card] [Card] [Card]           │
   ├──────────────────────┴───────────────────────────────────┤
   │                    S-CURVE CHART                          │
   │  [SPI Card]                                               │
   │  ╱──── Baseline (dashed blue)                            │
   │ ╱───── Recovery (dotted orange)                          │
   │╱══════ Actual (solid green)                              │
   ├──────────────────────────────────────────────────────────┤
   │                SPI TREND BY DISCIPLINE                    │
   └──────────────────────────────────────────────────────────┘
   ```

2. **Tab warna** — gunakan palette:

   | Element | Color |
   |---------|-------|
   | Background | `#FFFFFF` |
   | Header text | `#1A1A1A` |
   | Red (Delay/Negative) | `#FF4444` |
   | Yellow (On Track) | `#FFCC00` |
   | Green (Ahead/Positive) | `#44BB44` |
   | Blue (Baseline Plan) | `#1F78B4` |
   | Orange (Recovery) | `#FF7F00` |

---

## Step 9 — Publish ke Power BI Service

```bash
# Di Power BI Desktop:
# File → Publish → Power BI Service → pilih workspace → Select
```

Setelah publish, setup auto-refresh:

1. Buka https://app.powerbi.com → workspace kamu → dataset
2. **Settings** → **Scheduled refresh**
3. Atur jadwal (misalnya: **Daily**, Senin pukul **07:00**)
4. **Gateway connection** → tambahkan PostgreSQL data source jika server tidak public

---

## Step 10 — Setiap Ada Data Baru

```bash
# Di terminal Linux/WSL, dari folder project:
cd weekly-progress-dashboard

# Jalankan pipeline (jika belum otomatis via Airflow)
uv run python scripts/pipeline.py

# Power BI akan auto-refresh sesuai jadwal di Step 9
# Atau manual: buka Power BI Desktop → Home → Refresh
```

---

## Appendix: Troubleshooting

| Masalah | Solusi |
|---------|--------|
| `vw_pbi_*` tidak muncul di Navigator | Jalankan: `uv run python -c "from app.database import get_session; from sqlalchemy import text; s=get_session(); s.execute(text(open('sql/views/vw_pbi_wrappers.sql').read())); s.__enter__().commit()"` |
| "No such host" | Pastikan PostgreSQL jalan: `docker compose ps` — harus `healthy` |
| "Authentication failed" | Username: `etl_user`, Password: `changeme`, Port: `5434` |
| Data kosong | Jalankan `uv run python scripts/pipeline.py` dulu |
| ODBC driver tidak ditemukan | Install ulang psqlODBC x64 dari https://www.postgresql.org/ftp/odbc/versions/ms/ |
| Port blocked di Windows | Di PowerShell: `New-NetFirewallRule -DisplayName "PostgreSQL" -Direction Inbound -LocalPort 5434 -Protocol TCP -Action Allow` |

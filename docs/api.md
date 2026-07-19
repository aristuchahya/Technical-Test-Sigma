# API Reference (Future Enhancement)

## Overview

This document outlines the planned REST API for programmatic access to progress data.

Currently, data is accessed directly via **Grafana** connecting to PostgreSQL materialized views. The API layer would sit between Grafana and the database for additional access control and aggregation logic.

## Endpoints

### GET /api/v1/progress/weekly

Fetch the full 16-column weekly progress table for a project.

**Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| project_id | int | yes | Project identifier |
| week | int | yes | ISO week number (1-53) |
| year | int | yes | Report year |

**Response:**
```json
{
  "project_id": 1,
  "week": 10,
  "year": 2026,
  "date": "2026-03-06",
  "disciplines": [
    {
      "no": 1,
      "description": "Engineering",
      "weight_factor": 0.05,
      "previous": {
        "plan": 0.0000,
        "recovery": 0.0000,
        "actual": 0.0000,
        "variance": 0.0000
      },
      "this_week": {
        "plan": 0.0000,
        "recovery": 0.0000,
        "actual": 0.0000,
        "variance": 0.0000
      },
      "cumulative": {
        "plan": 1.0000,
        "recovery": 1.0001,
        "actual": 0.9986,
        "variance": -0.0014
      },
      "spi": 0.00,
      "status": "Delay",
      "traffic_lights": {
        "previous_variance": "Green",
        "this_week_variance": "Green",
        "cumulative_variance": "Red"
      }
    }
  ],
  "overall_kpi": {
    "weekly_actual": 0.0076,
    "weekly_plan": 0.0105,
    "weekly_variance": -0.0029,
    "cumulative_actual": 0.7911,
    "cumulative_plan": 0.9415,
    "cumulative_variance": -0.1504,
    "spi": 0.72
  }
}
```

### GET /api/v1/progress/scurve

Fetch S-Curve data for visualization.

**Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| project_id | int | yes | Project identifier |
| discipline_id | int | no | Discipline filter (default: all/Overall) |

**Response:**
```json
{
  "project_id": 1,
  "series": [
    {
      "date": "2025-01-03",
      "baseline_plan": 0.0000,
      "recovery_plan": 0.0000,
      "actual_progress": 0.0000
    }
  ]
}
```

### GET /api/v1/progress/spi-trend

Fetch SPI trend for recent weeks.

**Parameters:**
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| project_id | int | yes | Project identifier |
| discipline_id | int | no | Discipline filter |
| weeks | int | no | Number of recent weeks (default: 12) |

### GET /api/v1/progress/status

Fetch current status summary across all disciplines.

**Response:**
```json
{
  "project_id": 1,
  "week": 10,
  "year": 2026,
  "disciplines": [
    {
      "name": "Overall",
      "spi": 0.72,
      "status": "Delay",
      "cumulative_variance": -0.1504,
      "traffic_light": "Red"
    }
  ]
}
```

---

## Status & Traffic Light Rules (Server-Side)

These rules are applied at the database/view layer and returned by the API:

| Indicator | Rule |
|-----------|------|
| **SPI Status** | SPI > 1 → `Ahead`, SPI = 1 → `On Track`, SPI < 1 → `Delay` |
| **Variance Traffic Light** | `cumulative_actual < cumulative_recovery` → `Red`, else `Green` |

---

*Note: API implementation is planned as a future enhancement. Currently, all data is accessed directly via Grafana connecting to PostgreSQL materialized views (`vw_progress_table`, `vw_spi`, `vw_scurve`).*

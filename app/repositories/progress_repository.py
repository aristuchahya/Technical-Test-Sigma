

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text

from app.database import get_session
from app.logger import get_logger

logger = get_logger(__name__)


class ProgressRepository:
    """Data access layer for progress-related queries."""

    def get_weekly_progress(
        self,
        project_id: int,
        week: int,
        year: int,
    ) -> dict[str, Any]:
        """Fetch weekly progress for a given project and week."""
        with get_session() as session:
            result = session.execute(
                text(
                    """
                    SELECT
                        dd.discipline_name,
                        fp.plan,
                        fp.recovery,
                        fp.actual,
                        fp.variance,
                        fp.spi,
                        fp.traffic_light,
                        fp.status
                    FROM epc_dw.fact_progress fp
                    JOIN epc_dw.dim_discipline dd ON fp.discipline_id = dd.discipline_id
                    WHERE fp.project_id = :project_id
                      AND fp.report_week = :week
                      AND fp.report_year = :year
                    ORDER BY dd.sort_order
                    """
                ),
                {"project_id": project_id, "week": week, "year": year},
            )
            return [row._asdict() for row in result]

    def get_cumulative_kpi(self, project_id: int, week: int, year: int) -> dict[str, Any]:
        """Fetch cumulative KPIs."""
        with get_session() as session:
            result = session.execute(
                text(
                    """
                    SELECT
                        SUM(fp.cumulative_plan)   AS total_cumulative_plan,
                        SUM(fp.cumulative_actual)  AS total_cumulative_actual,
                        SUM(fp.cumulative_variance) AS total_cumulative_variance,
                        AVG(fp.spi)                AS avg_spi
                    FROM epc_dw.fact_progress fp
                    WHERE fp.project_id = :project_id
                      AND fp.report_week = :week
                      AND fp.report_year = :year
                    """
                ),
                {"project_id": project_id, "week": week, "year": year},
            )
            row = result.fetchone()
            return row._asdict() if row else {}

    def get_scurve_data(
        self,
        project_id: int,
        discipline_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch S-Curve data for visualization."""
        query = """
            SELECT
                c.date,
                c.week AS report_week,
                c.week_label,
                c.year AS report_year,
                dd.discipline_name,
                fp.cumulative_plan    AS baseline_plan,
                fp.cumulative_recovery AS recovery_plan,
                fp.cumulative_actual  AS actual_progress
            FROM epc_dw.fact_progress fp
            JOIN epc_dw.dim_calendar c ON fp.date_id = c.date_id
            JOIN epc_dw.dim_discipline dd ON fp.discipline_id = dd.discipline_id
            WHERE fp.project_id = :project_id
        """
        params: dict[str, Any] = {"project_id": project_id}

        if discipline_id is not None:
            query += " AND fp.discipline_id = :discipline_id"
            params["discipline_id"] = discipline_id

        query += " ORDER BY c.date, dd.sort_order"

        with get_session() as session:
            result = session.execute(text(query), params)
            return [row._asdict() for row in result]

    def get_spi_trend(
        self,
        project_id: int,
        weeks: int = 12,
    ) -> list[dict[str, Any]]:
        """Fetch SPI trend for recent weeks."""
        with get_session() as session:
            result = session.execute(
                text(
                    """
                    SELECT
                        c.week_label,
                        c.date,
                        dd.discipline_name,
                        fp.spi,
                        fp.status,
                        fp.traffic_light
                    FROM epc_dw.fact_progress fp
                    JOIN epc_dw.dim_calendar c ON fp.date_id = c.date_id
                    JOIN epc_dw.dim_discipline dd ON fp.discipline_id = dd.discipline_id
                    WHERE fp.project_id = :project_id
                    ORDER BY c.date DESC, dd.sort_order
                    LIMIT :limit
                    """
                ),
                {"project_id": project_id, "limit": weeks},
            )
            return [row._asdict() for row in result]

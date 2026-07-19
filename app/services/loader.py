"""Data loader: insert transformed data into PostgreSQL."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from app.database import get_session
from app.logger import get_logger

logger = get_logger(__name__)

# Columns in DataFrame → fact_progress column names
COLUMN_MAP = {
    "project_id": "project_id",
    "discipline_id": "discipline_id",
    "date_id": "date_id",
    "report_week": "report_week",
    "report_year": "report_year",
    "weight_factor": "weight_factor",
    "plan": "plan",
    "recovery": "recovery",
    "actual": "actual",
    "variance": "variance",
    "cumulative_plan": "cumulative_plan",
    "cumulative_recovery": "cumulative_recovery",
    "cumulative_actual": "cumulative_actual",
    "cumulative_variance": "cumulative_variance",
    "spi": "spi",
    "traffic_light": "traffic_light",
    "status": "status",
}

UPSERT_SQL = """
    INSERT INTO epc_dw.fact_progress (
        project_id, discipline_id, date_id,
        report_week, report_year, weight_factor,
        plan, recovery, actual, variance,
        cumulative_plan, cumulative_recovery, cumulative_actual, cumulative_variance,
        spi, traffic_light, status,
        created_at, updated_at
    ) VALUES (
        :project_id, :discipline_id, :date_id,
        :report_week, :report_year, :weight_factor,
        :plan, :recovery, :actual, :variance,
        :cumulative_plan, :cumulative_recovery, :cumulative_actual, :cumulative_variance,
        :spi, :traffic_light, :status,
        NOW(), NOW()
    )
    ON CONFLICT (project_id, discipline_id, report_week, report_year)
    DO UPDATE SET
        weight_factor = EXCLUDED.weight_factor,
        plan = EXCLUDED.plan,
        recovery = EXCLUDED.recovery,
        actual = EXCLUDED.actual,
        variance = EXCLUDED.variance,
        cumulative_plan = EXCLUDED.cumulative_plan,
        cumulative_recovery = EXCLUDED.cumulative_recovery,
        cumulative_actual = EXCLUDED.cumulative_actual,
        cumulative_variance = EXCLUDED.cumulative_variance,
        spi = EXCLUDED.spi,
        traffic_light = EXCLUDED.traffic_light,
        status = EXCLUDED.status,
        updated_at = NOW()
"""


class PostgresLoader:
    """Load transformed progress data into PostgreSQL fact table using raw SQL."""

    def __init__(self, chunk_size: int = 5000) -> None:
        self.chunk_size = chunk_size
        self._project_cache: dict[str, int] = {}
        self._discipline_cache: dict[str, int] = {}
        self._date_cache: dict[str, int] = {}

    def load(self, df: pd.DataFrame) -> int:
        """Resolve foreign keys and upsert progress data. Returns row count."""
        if df.empty:
            logger.warning("Empty DataFrame — nothing to load")
            return 0

        # Resolve foreign keys
        df = self._resolve_foreign_keys(df)

        total_loaded = 0
        with get_session() as session:
            for i in range(0, len(df), self.chunk_size):
                chunk = df.iloc[i : i + self.chunk_size]
                loaded = self._upsert_chunk(session, chunk)
                total_loaded += loaded
                logger.info("Chunk {}/{}: {} rows", i // self.chunk_size + 1,
                            max(1, len(df) // self.chunk_size), loaded)

        logger.info("Total rows upserted: {}", total_loaded)
        return total_loaded

    def _resolve_foreign_keys(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resolve project_code → project_id, discipline → discipline_id, date → date_id."""
        df = df.copy()

        with get_session() as session:
            # Resolve project_code → project_id
            if "project_code" in df.columns:
                rows = session.execute(
                    text("SELECT project_id, project_code FROM epc_dw.dim_project")
                ).fetchall()
                code_to_id = {r.project_code: r.project_id for r in rows}
                df["project_id"] = df["project_code"].map(code_to_id).fillna(0).astype(int)
                logger.info("Resolved {} unique projects", len(code_to_id))

            # Resolve discipline → discipline_id
            if "discipline" in df.columns:
                rows = session.execute(
                    text("SELECT discipline_id, discipline_name FROM epc_dw.dim_discipline")
                ).fetchall()
                name_to_id = {r.discipline_name.upper(): r.discipline_id for r in rows}
                df["discipline_id"] = df["discipline"].str.upper().map(name_to_id).fillna(0).astype(int)
                logger.info("Resolved {} unique disciplines", len(name_to_id))

            # Resolve date → date_id
            if "date" in df.columns:
                rows = session.execute(
                    text("SELECT date_id, date FROM epc_dw.dim_calendar")
                ).fetchall()
                date_to_id = {r.date: r.date_id for r in rows}
                # Ensure date is date object, not Timestamp
                df["date_id"] = df["date"].apply(
                    lambda d: date_to_id.get(d.date() if hasattr(d, "date") else d, 0)
                ).astype(int)
                logger.info("Resolved {} unique dates", len(date_to_id))

        # Map week/year to report_week/report_year
        if "week" in df.columns:
            df["report_week"] = df["week"].astype(int)
        if "year" in df.columns:
            df["report_year"] = df["year"].astype(int)

        return df

    def _upsert_chunk(self, session, chunk: pd.DataFrame) -> int:
        """Upsert a chunk using raw SQL, one record per sub-transaction."""
        if chunk.empty:
            return 0

        count = 0
        errors = 0
        for _, row in chunk.iterrows():
            record = {}
            for df_col, db_col in COLUMN_MAP.items():
                if df_col in chunk.columns:
                    val = row[df_col]
                    if hasattr(val, "item"):
                        val = val.item()
                    if pd.isna(val):
                        val = 0
                    record[db_col] = val

            # Use SAVEPOINT so one failed record doesn't abort the entire transaction
            try:
                session.begin_nested()
                session.execute(text(UPSERT_SQL), record)
                session.commit()
                count += 1
            except Exception:
                session.rollback()  # Rollback only the savepoint, not the whole tx
                errors += 1
                if errors <= 3:
                    logger.warning("Skipped record (FK missing?): project_id={}, discipline_id={}, week={}",
                                   record.get("project_id"), record.get("discipline_id"), record.get("report_week"))

        if errors > 0:
            logger.warning("{}/{} records skipped (likely missing dim data — seed dim_project first)", errors, errors + count)

        return count

    def refresh_materialized_views(self) -> None:
        """Refresh all materialized views and ensure PBI wrapper views exist."""
        mat_views = [
            "epc_dw.vw_progress_table",
            "epc_dw.vw_progress_dashboard",
            "epc_dw.vw_spi",
            "epc_dw.vw_scurve",
        ]
        # Regular views wrapping materialized views (for Power BI compatibility)
        pbi_wrappers = {
            "epc_dw.vw_pbi_progress_table": "epc_dw.vw_progress_table",
            "epc_dw.vw_pbi_dashboard": "epc_dw.vw_progress_dashboard",
            "epc_dw.vw_pbi_spi": "epc_dw.vw_spi",
            "epc_dw.vw_pbi_scurve": "epc_dw.vw_scurve",
        }

        with get_session() as session:
            # Step 1: Refresh materialized views
            for view in mat_views:
                try:
                    session.execute(text(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view}"))
                    session.commit()
                    logger.info("Refreshed: {}", view)
                except Exception:
                    session.rollback()
                    logger.warning("CONCURRENTLY refresh failed for {} — trying non-concurrent", view)
                    try:
                        session.execute(text(f"REFRESH MATERIALIZED VIEW {view}"))
                        session.commit()
                        logger.info("Refreshed (non-concurrent): {}", view)
                    except Exception:
                        session.rollback()
                        logger.exception("Failed to refresh: {}", view)

            # Step 2: Ensure PBI wrapper views exist
            for regular_name, matview_name in pbi_wrappers.items():
                try:
                    session.execute(text(
                        f"CREATE OR REPLACE VIEW {regular_name} AS "
                        f"SELECT * FROM {matview_name}"
                    ))
                    session.commit()
                    logger.info("Ensured PBI wrapper: {}", regular_name)
                except Exception:
                    session.rollback()
                    logger.exception("Failed to ensure PBI wrapper: {}", regular_name)

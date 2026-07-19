"""Load: PostgreSQL.

Upserts transformed progress data into PostgreSQL Data Warehouse.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.config import config
from app.database import dispose_engine
from app.logger import get_logger, setup_logging
from app.services.loader import PostgresLoader

setup_logging()
logger = get_logger(__name__)


def load_to_postgres(
    input_path: str = "data/processed/final_progress.parquet",
    refresh_views: bool = True,
) -> int:
    """Load final progress data into PostgreSQL fact table."""
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No final data found at {} — skipping load", input_path)
        return 0

    df = pd.read_parquet(input_path)
    logger.info("Loading {} rows into PostgreSQL", len(df))

    loader = PostgresLoader(chunk_size=config.database.batch_chunk_size)
    rows = loader.load(df)

    if refresh_views and rows > 0:
        loader.refresh_materialized_views()

    dispose_engine()
    logger.info("Load complete: {} rows upserted. Grafana dashboard auto-refreshes from views.", rows)
    return rows


if __name__ == "__main__":
    load_to_postgres()

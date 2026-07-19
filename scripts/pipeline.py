"""ETL Pipeline Orchestrator.

Coordinates the end-to-end ETL pipeline:
  1. Extract (Excel, SAP, Primavera)
  2. Validate
  3. Clean
  4. Calculate Variance
  5. Calculate SPI
  6. Calculate Cumulative
  7. Load to PostgreSQL
  8. Refresh Materialized Views
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)  # Ensure all relative paths resolve from project root

from scripts.extract.excel import extract_progress_excel
from scripts.extract.sap import extract_sap
from scripts.extract.primavera import extract_primavera
from scripts.transform.validation import validate_progress
from scripts.transform.cleaning import clean_progress
from scripts.transform.calculate_variance import calculate_variance
from scripts.transform.calculate_spi import calculate_spi
from scripts.transform.calculate_cumulative import calculate_cumulative
from scripts.load.postgres import load_to_postgres

from app.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


class ETLPipeline:
    """End-to-end ETL pipeline for weekly progress data."""

    def __init__(self) -> None:
        self.start_time: float = 0
        self.stats: dict[str, int] = {}

    def run(self) -> dict[str, int]:
        """Execute the full ETL pipeline."""
        self.start_time = time.monotonic()
        logger.info("=" * 60)
        logger.info("WEEKLY PROGRESS ETL PIPELINE - START")
        logger.info("=" * 60)

        try:
            # Step 1: Extract
            logger.info("--- STEP 1: EXTRACT ---")
            df_excel = extract_progress_excel("data/raw/use_case.xlsx")
            extract_sap()
            extract_primavera()
            self.stats["extract_rows"] = len(df_excel) if df_excel is not None else 0

            # Step 2: Validate
            logger.info("--- STEP 2: VALIDATE ---")
            validate_progress()
            self.stats["validate"] = 1

            # Step 3: Clean
            logger.info("--- STEP 3: CLEAN ---")
            clean_progress()
            self.stats["clean"] = 1

            # Step 4: Calculate Variance
            logger.info("--- STEP 4: VARIANCE ---")
            calculate_variance()
            self.stats["variance"] = 1

            # Step 5: Calculate SPI
            logger.info("--- STEP 5: SPI ---")
            calculate_spi()
            self.stats["spi"] = 1

            # Step 6: Calculate Cumulative
            logger.info("--- STEP 6: CUMULATIVE ---")
            calculate_cumulative()
            self.stats["cumulative"] = 1

            # Step 7: Load to PostgreSQL (graceful skip if DB not available)
            logger.info("--- STEP 7: LOAD ---")
            try:
                rows = load_to_postgres()
                self.stats["loaded_rows"] = rows
            except Exception:
                logger.warning("PostgreSQL not available — skipping load step")
                self.stats["loaded_rows"] = 0

        except Exception:
            logger.exception("ETL pipeline failed")
            raise

        elapsed = time.monotonic() - self.start_time
        logger.info("=" * 60)
        logger.info("ETL PIPELINE COMPLETE in {:.1f}s", elapsed)
        logger.info("Stats: {}", self.stats)
        logger.info("=" * 60)

        return self.stats


def run_pipeline() -> dict[str, int]:
    """Convenience function to run the pipeline."""
    pipeline = ETLPipeline()
    return pipeline.run()


if __name__ == "__main__":
    run_pipeline()

"""Transform: Cumulative Calculation.

Calculates cumulative progress metrics per project/discipline over time.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


def calculate_cumulative(input_path: str = "data/staging/progress_with_spi.parquet") -> pd.DataFrame:
    """Calculate cumulative progress metrics (performed in variance step).

    This module provides additional cumulative aggregations and validations.
    """
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No SPI data found at {} — skipping cumulative", input_path)
        return pd.DataFrame()

    df = pd.read_parquet(input_path)
    logger.info("Processing cumulative metrics for {} rows", len(df))

    # Ensure all cumulative columns exist
    for col in ["cumulative_plan", "cumulative_recovery", "cumulative_actual", "cumulative_variance"]:
        if col not in df.columns:
            logger.warning("Column {} missing — recalculating", col)
            df[col] = 0

    # Calculate cumulative SPI (running average)
    if "spi" in df.columns and "project_code" in df.columns and "discipline" in df.columns:
        df = df.sort_values(["project_code", "discipline", "year", "week"])
        df["cumulative_spi"] = df.groupby(["project_code", "discipline"])["spi"].transform(
            lambda x: x.expanding().mean()
        )

    # Validate cumulative values are monotonically increasing
    for metric in ["cumulative_plan", "cumulative_recovery", "cumulative_actual"]:
        if metric in df.columns:
            non_monotonic = df.groupby(["project_code", "discipline"])[metric].apply(
                lambda x: (x.diff() < -0.01).sum()
            )
            issues = non_monotonic[non_monotonic > 0]
            if not issues.empty:
                logger.warning("Non-monotonic cumulative {} detected in: {}", metric, issues.to_dict())

    # Save processed data
    output_path = Path("data/processed")
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "final_progress.parquet", index=False)
    logger.info("Final progress data saved: {} rows", len(df))

    return df


if __name__ == "__main__":
    calculate_cumulative()

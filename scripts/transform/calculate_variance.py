"""Transform: Variance Calculation.

Calculates weekly variance and cumulative variance.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging
from app.services.transformer import BusinessCalculator

setup_logging()
logger = get_logger(__name__)


def calculate_variance(input_path: str = "data/staging/cleaned_progress.parquet") -> pd.DataFrame:
    """Calculate weekly variance and cumulative variance."""
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No cleaned data found at {} — skipping variance", input_path)
        return pd.DataFrame()

    df = pd.read_parquet(input_path)
    logger.info("Calculating variance for {} rows", len(df))

    calc = BusinessCalculator()
    df = calc.calculate_variance(df)
    df = calc.calculate_cumulative(df)

    # Save
    output_path = Path("data/staging")
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "progress_with_variance.parquet", index=False)
    logger.info("Variance calculated and saved: {} rows", len(df))

    return df


if __name__ == "__main__":
    calculate_variance()

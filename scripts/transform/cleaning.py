"""Transform: Data Cleaning.

Standardizes data formats, trims whitespace, handles missing values.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging
from app.services.transformer import DataCleaner

setup_logging()
logger = get_logger(__name__)


def clean_progress(input_path: str = "data/staging/validated_progress.parquet") -> pd.DataFrame:
    """Clean validated progress data."""
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No validated data found at {} — skipping cleaning", input_path)
        return pd.DataFrame()

    df = pd.read_parquet(input_path)
    logger.info("Cleaning {} rows", len(df))

    cleaner = DataCleaner()
    clean_df = cleaner.clean(df)

    # Save cleaned data
    output_path = Path("data/staging")
    output_path.mkdir(parents=True, exist_ok=True)
    clean_df.to_parquet(output_path / "cleaned_progress.parquet", index=False)
    logger.info("Cleaned data saved: {} rows", len(clean_df))

    return clean_df


if __name__ == "__main__":
    clean_progress()

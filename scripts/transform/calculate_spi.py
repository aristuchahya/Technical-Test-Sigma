"""Transform: SPI Calculation.

Calculates Schedule Performance Index and assigns status.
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


def calculate_spi(input_path: str = "data/staging/progress_with_variance.parquet") -> pd.DataFrame:
    """Calculate SPI and assign schedule status."""
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No variance data found at {} — skipping SPI", input_path)
        return pd.DataFrame()

    df = pd.read_parquet(input_path)
    logger.info("Calculating SPI for {} rows", len(df))

    calc = BusinessCalculator()
    df = calc.calculate_spi(df)
    df = calc.assign_traffic_light(df)
    df = calc.assign_status(df)

    # Save
    output_path = Path("data/staging")
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "progress_with_spi.parquet", index=False)
    logger.info("SPI calculated and saved: {} rows", len(df))

    # Summary
    status_counts = df["status"].value_counts().to_dict()
    traffic_counts = df["traffic_light"].value_counts().to_dict()
    logger.info("Status distribution: {}", status_counts)
    logger.info("Traffic light distribution: {}", traffic_counts)

    return df


if __name__ == "__main__":
    calculate_spi()

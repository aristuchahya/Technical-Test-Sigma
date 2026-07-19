"""Transform: Data Validation.

Validates extracted data for completeness, correctness, and consistency.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging
from app.services.transformer import DataValidator

setup_logging()
logger = get_logger(__name__)


def validate_progress(input_path: str = "data/staging/extracted_progress.parquet") -> pd.DataFrame:
    """Validate extracted progress data and return clean DataFrame."""
    input_file = Path(input_path)
    if not input_file.exists():
        logger.warning("No extracted data found at {} — skipping validation", input_path)
        return pd.DataFrame()

    df = pd.read_parquet(input_path)
    logger.info("Validating {} rows", len(df))

    validator = DataValidator()
    clean_df, stats = validator.validate(df)

    # Save validated data
    output_path = Path("data/staging")
    output_path.mkdir(parents=True, exist_ok=True)
    clean_df.to_parquet(output_path / "validated_progress.parquet", index=False)

    # Save validation report
    import json

    report_path = output_path / "validation_report.json"
    report_path.write_text(json.dumps(stats, indent=2))
    logger.info("Validation report saved to {}", report_path)

    return clean_df


if __name__ == "__main__":
    validate_progress()

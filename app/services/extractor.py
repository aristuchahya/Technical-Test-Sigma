"""Data extraction from source files (Excel, SAP, Primavera)."""

from __future__ import annotations

import glob
from pathlib import Path
from typing import Any

import pandas as pd

from app.logger import get_logger

logger = get_logger(__name__)


class ExcelExtractor:
    """Extract progress data from Excel source files."""

    REQUIRED_COLUMNS = [
        "project_code",
        "discipline",
        "week",
        "year",
        "plan",
        "recovery",
        "actual",
        "weight_factor",
    ]

    def __init__(self, raw_path: str = "data/raw") -> None:
        self.raw_path = Path(raw_path)

    def extract(self) -> pd.DataFrame:
        """Extract all Excel files from raw directory and return a combined DataFrame."""
        excel_files = glob.glob(str(self.raw_path / "*.xlsx"))
        logger.info("Found {} Excel file(s) in {}", len(excel_files), self.raw_path)

        if not excel_files:
            logger.warning("No Excel files found in {}", self.raw_path)
            return pd.DataFrame()

        dfs: list[pd.DataFrame] = []
        for f in excel_files:
            try:
                df = pd.read_excel(f, engine="openpyxl")
                dfs.append(df)
                logger.info("Loaded {}: {} rows", Path(f).name, len(df))
            except Exception:
                logger.exception("Failed to read {}", f)

        if not dfs:
            return pd.DataFrame()

        combined = pd.concat(dfs, ignore_index=True)
        logger.info("Combined data: {} rows, {} columns", len(combined), len(combined.columns))
        return combined

    def validate_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate that required columns are present."""
        missing = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        return df[self.REQUIRED_COLUMNS]

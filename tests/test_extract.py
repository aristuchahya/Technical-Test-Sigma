"""Tests for data extraction module."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from app.services.extractor import ExcelExtractor


@pytest.fixture
def sample_excel_data():
    """Create a temporary Excel file with sample progress data."""
    df = pd.DataFrame({
        "project_code": ["PRJ001", "PRJ001", "PRJ002"],
        "discipline": ["ENGINEERING", "PROCUREMENT", "CONSTRUCTION"],
        "week": [1, 1, 1],
        "year": [2024, 2024, 2024],
        "plan": [10.5, 5.0, 8.0],
        "recovery": [10.0, 5.0, 7.5],
        "actual": [11.0, 4.8, 7.0],
        "weight_factor": [0.3, 0.3, 0.4],
    })
    return df


class TestExcelExtractor:
    def test_validate_columns_success(self, sample_excel_data):
        extractor = ExcelExtractor()
        result = extractor.validate_columns(sample_excel_data)
        assert len(result) == 3
        assert list(result.columns) == extractor.REQUIRED_COLUMNS

    def test_validate_columns_missing(self):
        extractor = ExcelExtractor()
        df = pd.DataFrame({"project_code": ["A"], "discipline": ["B"]})
        with pytest.raises(ValueError, match="Missing required columns"):
            extractor.validate_columns(df)

    def test_extract_empty_directory(self):
        extractor = ExcelExtractor(raw_path="/nonexistent/path")
        result = extractor.extract()
        assert result.empty

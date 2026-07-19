"""Tests for data transformation module."""

from __future__ import annotations

import pandas as pd
import pytest

from app.services.transformer import BusinessCalculator, DataCleaner, DataValidator


@pytest.fixture
def sample_raw_data():
    return pd.DataFrame({
        "project_code": ["PRJ001", "PRJ001", "PRJ002"],
        "discipline": ["engineering", "procurement", "CONSTRUCTION"],
        "week": [1, 1, 1],
        "year": [2024, 2024, 2024],
        "plan": [10.0, 5.0, 0.0],
        "recovery": [10.0, 5.0, 5.0],
        "actual": [11.0, 4.0, 0.0],
        "weight_factor": [0.4, 0.3, 0.3],
    })


class TestDataValidator:
    def test_validate_clean_data(self, sample_raw_data):
        validator = DataValidator()
        clean_df, stats = validator.validate(sample_raw_data)
        assert stats["total_rows"] == 3
        assert len(clean_df) == 3

    def test_validate_handles_empty(self):
        validator = DataValidator()
        df, stats = validator.validate(pd.DataFrame())
        assert df.empty
        assert stats["total_rows"] == 0


class TestDataCleaner:
    def test_clean_uppercases_strings(self, sample_raw_data):
        cleaner = DataCleaner()
        result = cleaner.clean(sample_raw_data.copy())
        assert (result["discipline"] == ["ENGINEERING", "PROCUREMENT", "CONSTRUCTION"]).all()

    def test_clean_fills_missing_numeric(self):
        cleaner = DataCleaner()
        df = pd.DataFrame({
            "project_code": ["PRJ001"],
            "discipline": ["Engineering"],
            "week": [1],
            "year": [2024],
            "plan": [None],
            "recovery": [None],
            "actual": [None],
            "weight_factor": [None],
        })
        result = cleaner.clean(df)
        assert result["plan"].iloc[0] == 0
        assert result["actual"].iloc[0] == 0


class TestBusinessCalculator:
    def test_calculate_variance(self, sample_raw_data):
        calc = BusinessCalculator()
        result = calc.calculate_variance(sample_raw_data.copy())
        assert result["variance"].iloc[0] == 1.0  # 11 - 10
        assert result["variance"].iloc[1] == -1.0  # 4 - 5

    def test_calculate_spi(self, sample_raw_data):
        calc = BusinessCalculator()
        result = calc.calculate_spi(sample_raw_data.copy())
        assert result["spi"].iloc[0] == 1.1  # 11 / 10
        assert result["spi"].iloc[1] == 0.8  # 4 / 5
        assert result["spi"].iloc[2] == 0.0  # 0 / 0 → 0

    def test_assign_traffic_light(self, sample_raw_data):
        calc = BusinessCalculator()
        result = calc.assign_traffic_light(sample_raw_data.copy())
        assert result["traffic_light"].iloc[0] == "Green"   # actual > recovery
        assert result["traffic_light"].iloc[1] == "Red"     # actual < recovery

    def test_assign_status(self):
        calc = BusinessCalculator()
        df = pd.DataFrame({"spi": [1.5, 1.0, 0.8]})
        result = calc.assign_status(df)
        assert result["status"].iloc[0] == "Ahead"
        assert result["status"].iloc[2] == "Delay"

    def test_calculate_cumulative(self, sample_raw_data):
        calc = BusinessCalculator()
        result = calc.calculate_cumulative(sample_raw_data.copy())
        assert "cumulative_plan" in result.columns
        assert "cumulative_actual" in result.columns
        assert "cumulative_variance" in result.columns

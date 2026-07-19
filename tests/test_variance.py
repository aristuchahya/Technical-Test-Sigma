"""Tests for variance calculations."""

from __future__ import annotations

import pandas as pd

from app.services.calculator import Calculator


class TestVariance:
    def test_weekly_variance_positive(self):
        calc = Calculator()
        result = calc.weekly_variance(
            pd.Series([15.0]),
            pd.Series([10.0]),
        )
        assert result.iloc[0] == 5.0

    def test_weekly_variance_negative(self):
        calc = Calculator()
        result = calc.weekly_variance(
            pd.Series([8.0]),
            pd.Series([10.0]),
        )
        assert result.iloc[0] == -2.0

    def test_weekly_variance_zero(self):
        calc = Calculator()
        result = calc.weekly_variance(
            pd.Series([10.0]),
            pd.Series([10.0]),
        )
        assert result.iloc[0] == 0.0

    def test_cumulative_variance(self):
        calc = Calculator()
        result = calc.cumulative_variance(
            pd.Series([50.0, 100.0]),
            pd.Series([45.0, 95.0]),
        )
        assert result.iloc[0] == 5.0
        assert result.iloc[1] == 5.0

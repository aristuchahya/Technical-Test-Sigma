"""Tests for SPI calculation logic."""

from __future__ import annotations

import pandas as pd

from app.services.calculator import Calculator


class TestSPI:
    def test_spi_ahead(self):
        calc = Calculator()
        spi = calc.spi(pd.Series([12.0]), pd.Series([10.0]))
        assert spi.iloc[0] == 1.2

    def test_spi_on_track(self):
        calc = Calculator()
        spi = calc.spi(pd.Series([10.0]), pd.Series([10.0]))
        assert spi.iloc[0] == 1.0

    def test_spi_delay(self):
        calc = Calculator()
        spi = calc.spi(pd.Series([8.0]), pd.Series([10.0]))
        assert spi.iloc[0] == 0.8

    def test_spi_division_by_zero(self):
        calc = Calculator()
        spi = calc.spi(pd.Series([5.0]), pd.Series([0.0]))
        assert spi.iloc[0] == 0.0

    def test_determine_status(self):
        calc = Calculator()
        assert calc.determine_status(1.5) == "Ahead"
        assert calc.determine_status(1.0) == "On Track"
        assert calc.determine_status(0.8) == "Delay"

    def test_determine_traffic_light(self):
        calc = Calculator()
        assert calc.determine_traffic_light(10.0, 10.0) == "Green"
        assert calc.determine_traffic_light(9.0, 10.0) == "Red"
        assert calc.determine_traffic_light(11.0, 10.0) == "Green"

    def test_overall_weighted_progress(self):
        calc = Calculator()
        df = pd.DataFrame({
            "discipline": ["A", "B", "C"],
            "actual": [10.0, 20.0, 30.0],
            "weight_factor": [0.3, 0.3, 0.4],
        })
        result = calc.overall_weighted_progress(df)
        # (10*0.3 + 20*0.3 + 30*0.4) / (0.3+0.3+0.4) = 21.0
        assert result == 21.0



from __future__ import annotations

import pandas as pd

from app.logger import get_logger

logger = get_logger(__name__)


class Calculator:
    

    @staticmethod
    def weekly_variance(actual: pd.Series, plan: pd.Series) -> pd.Series:
        """Weekly Variance = Actual - Plan."""
        return actual - plan

    @staticmethod
    def cumulative_variance(cum_actual: pd.Series, cum_plan: pd.Series) -> pd.Series:
        """Cumulative Variance = Cumulative Actual - Cumulative Plan."""
        return cum_actual - cum_plan

    @staticmethod
    def spi(actual: pd.Series, plan: pd.Series) -> pd.Series:
        """SPI = Actual / Plan. Returns 0 when plan is 0."""
        return actual.div(plan.replace(0, pd.NA)).fillna(0).round(4)

    @staticmethod
    def determine_status(spi_value: float) -> str:
        """Determine schedule status from SPI value."""
        if spi_value > 1:
            return "Ahead"
        elif spi_value == 1:
            return "On Track"
        else:
            return "Delay"

    @staticmethod
    def determine_traffic_light(actual: float, recovery: float) -> str:
        """Determine traffic light color."""
        if actual >= recovery:
            return "Green"
        return "Red"

    @staticmethod
    def overall_weighted_progress(
        df: pd.DataFrame,
        discipline_col: str = "discipline",
        actual_col: str = "actual",
        weight_col: str = "weight_factor",
    ) -> float:
        """Calculate overall weighted progress across all disciplines."""
        if df.empty:
            return 0.0
        total_weight = df[weight_col].sum()
        if total_weight == 0:
            return 0.0
        return round((df[actual_col] * df[weight_col]).sum() / total_weight, 4)

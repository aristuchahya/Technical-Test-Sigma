"""Data transformation: validation, cleaning, and business calculations."""

from __future__ import annotations

import pandas as pd

from app.logger import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validate extracted data for completeness and correctness."""

    @staticmethod
    def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
        """Run all validations and return cleaned DataFrame with report."""
        stats: dict[str, int] = {
            "total_rows": len(df),
            "null_values": 0,
            "negative_progress": 0,
            "invalid_week": 0,
            "duplicates": 0,
        }

        if df.empty:
            return df, stats

        # Null check
        nulls = df.isnull().sum().sum()
        stats["null_values"] = int(nulls)
        if nulls > 0:
            logger.warning("Found {} null values — dropping rows", nulls)
            df = df.dropna()

        # Negative progress check
        numeric_cols = ["plan", "recovery", "actual", "weight_factor"]
        for col in numeric_cols:
            if col in df.columns:
                neg_count = int((df[col] < 0).sum())
                stats["negative_progress"] += neg_count

        # Week range check (1-53)
        if "week" in df.columns:
            invalid = (df["week"] < 1) | (df["week"] > 53)
            stats["invalid_week"] = int(invalid.sum())

        # Duplicate check
        if {"project_code", "discipline", "week", "year"}.issubset(df.columns):
            dup_cols = ["project_code", "discipline", "week", "year"]
            dup_count = int(df.duplicated(subset=dup_cols).sum())
            stats["duplicates"] = dup_count
            if dup_count > 0:
                logger.warning("Found {} duplicate rows — keeping first", dup_count)
                df = df.drop_duplicates(subset=dup_cols, keep="first")

        logger.info("Validation complete: {}", stats)
        return df, stats


class DataCleaner:
    """Clean and standardize extracted data."""

    @staticmethod
    def clean(df: pd.DataFrame) -> pd.DataFrame:
        """Apply standard cleaning rules to the DataFrame."""
        if df.empty:
            return df

        # Trim strings
        str_cols = df.select_dtypes(include="object").columns
        for col in str_cols:
            df[col] = df[col].astype(str).str.strip().str.upper()

        # Fill numeric defaults
        numeric_defaults = {"plan": 0, "recovery": 0, "actual": 0, "weight_factor": 0}
        for col, default in numeric_defaults.items():
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

        return df


class BusinessCalculator:
    """Calculate SPI, variance, cumulative values, and traffic light indicators."""

    @staticmethod
    def calculate_variance(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate weekly variance: Actual - Plan."""
        if "actual" in df.columns and "plan" in df.columns:
            df["variance"] = df["actual"] - df["plan"]
        return df

    @staticmethod
    def calculate_spi(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate Schedule Performance Index: Actual / Plan."""
        if "actual" in df.columns and "plan" in df.columns:
            df["spi"] = df.apply(
                lambda row: round(row["actual"] / row["plan"], 4) if row["plan"] != 0 else 0,
                axis=1,
            )
        return df

    @staticmethod
    def calculate_cumulative(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate cumulative progress per project/discipline."""
        if df.empty:
            return df

        group_cols = ["project_code", "discipline"]
        sort_cols = ["year", "week"]

        if all(c in df.columns for c in group_cols + sort_cols):
            df = df.sort_values(group_cols + sort_cols)
            for metric in ["plan", "recovery", "actual"]:
                if metric in df.columns:
                    cum_col = f"cumulative_{metric}"
                    df[cum_col] = df.groupby(group_cols)[metric].cumsum()

            # Cumulative variance
            if "cumulative_actual" in df.columns and "cumulative_plan" in df.columns:
                df["cumulative_variance"] = df["cumulative_actual"] - df["cumulative_plan"]

        return df

    @staticmethod
    def assign_traffic_light(df: pd.DataFrame) -> pd.DataFrame:
        """Assign traffic light based on actual vs recovery."""
        if "actual" in df.columns and "recovery" in df.columns:
            conditions = [
                df["actual"] >= df["recovery"],
                df["actual"] == df["recovery"],
                df["actual"] < df["recovery"],
            ]
            choices = ["Green", "Yellow", "Red"]
            df["traffic_light"] = pd.cut(
                df["actual"] - df["recovery"],
                bins=[float("-inf"), -0.001, 0, float("inf")],
                labels=["Red", "Yellow", "Green"],
            )
        return df

    @staticmethod
    def assign_status(df: pd.DataFrame) -> pd.DataFrame:
        """Assign schedule status based on SPI."""
        if "spi" in df.columns:
            conditions = [
                df["spi"] > 1,
                df["spi"] == 1,
                df["spi"] < 1,
            ]
            choices = ["Ahead", "On Track", "Delay"]
            df["status"] = pd.cut(
                df["spi"],
                bins=[float("-inf"), 0.999, 1.001, float("inf")],
                labels=["Delay", "On Track", "Ahead"],
            )
        return df

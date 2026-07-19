"""Extract: Parse EPC Weekly Progress Excel into standardized format.

Handles the wide-format Excel with structure:
  BASELINE PLAN / RECOVERY / ACTUAL rows per discipline (A-E)
  Cumulative values across 74 weekly date columns.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger

logger = get_logger(__name__)


# Mapping from letter code to discipline name
DISCIPLINE_MAP = {
    "A": "ENGINEERING",
    "B": "PROCUREMENT",
    "C": "CONSTRUCTION",
    "D": "COMMISSIONING",
    "E": "OVERALL",
}

# Mapping from Excel row label to our metric name
CATEGORY_MAP = {
    "BASELINE PLAN": "plan",
    "RECOVERY": "recovery",
    "ACTUAL": "actual",
}


def extract_progress_excel(filepath: str) -> pd.DataFrame:
    """Parse the EPC progress Excel file into standardized long-format DataFrame.

    Args:
        filepath: Path to the Excel file.

    Returns:
        DataFrame with columns:
        project_code, discipline, date, week, year,
        plan_cumulative, recovery_cumulative, actual_cumulative,
        plan, recovery, actual, weight_factor
    """
    path = Path(filepath)
    logger.info("Parsing: {}", path.name)

    # Read without headers — this Excel uses a presentation layout
    df_raw = pd.read_excel(path, engine="openpyxl", header=None)

    # --- Extract metadata ---
    project_name = str(df_raw.iloc[1, 1]).strip()
    project_code = _make_project_code(project_name)

    # --- Extract date columns from header row (row 5, cols 4+) ---
    dates = []
    for c in range(4, len(df_raw.columns)):
        val = df_raw.iloc[5, c]
        if pd.notna(val):
            dates.append(pd.Timestamp(val))

    logger.info(
        "Project: {} ({}) | {} weeks | {} to {}",
        project_name, project_code, len(dates),
        dates[0].strftime("%Y-%m-%d"), dates[-1].strftime("%Y-%m-%d"),
    )

    # --- Parse each section ---
    rows_all = []

    for row_idx in range(6, len(df_raw)):
        category_label = str(df_raw.iloc[row_idx, 0]).strip().upper()
        if category_label not in CATEGORY_MAP:
            continue

        letter = str(df_raw.iloc[row_idx, 1]).strip().upper()
        discipline = DISCIPLINE_MAP.get(letter)
        if discipline is None:
            continue

        metric = CATEGORY_MAP[category_label]
        weight = float(df_raw.iloc[row_idx, 3])

        # Extract cumulative values for each date
        cumulative_values = []
        for c in range(4, 4 + len(dates)):
            val = df_raw.iloc[row_idx, c]
            cumulative_values.append(float(val) if pd.notna(val) else None)

        # Build rows
        for i, (date, cum_val) in enumerate(zip(dates, cumulative_values)):
            week = date.isocalendar().week
            year = date.isocalendar().year
            rows_all.append({
                "project_code": project_code,
                "discipline": discipline,
                "date": date,
                "week": week,
                "year": year,
                "metric": metric,
                "cumulative": cum_val if cum_val is not None else 0.0,
                "weight_factor": weight,
            })

    df_long = pd.DataFrame(rows_all)
    logger.info("Parsed {} rows (long format)", len(df_long))

    # --- Pivot to merge plan / recovery / actual into one row per week ---
    df_pivot = df_long.pivot_table(
        index=["project_code", "discipline", "date", "week", "year", "weight_factor"],
        columns="metric",
        values="cumulative",
        aggfunc="first",
    ).reset_index()

    # Ensure all 3 metrics exist
    for col in ["plan", "recovery", "actual"]:
        if col not in df_pivot.columns:
            df_pivot[col] = 0.0

    # Rename cumulative columns
    df_pivot = df_pivot.rename(columns={
        "plan": "cumulative_plan",
        "recovery": "cumulative_recovery",
        "actual": "cumulative_actual",
    })

    # --- Compute weekly values from cumulative (diff) ---
    df_pivot = df_pivot.sort_values(["project_code", "discipline", "date"])
    for cum_col, weekly_col in [
        ("cumulative_plan", "plan"),
        ("cumulative_recovery", "recovery"),
        ("cumulative_actual", "actual"),
    ]:
        df_pivot[weekly_col] = df_pivot.groupby(
            ["project_code", "discipline"]
        )[cum_col].diff().fillna(df_pivot[cum_col])

    # Round for cleanliness
    for col in ["plan", "recovery", "actual",
                "cumulative_plan", "cumulative_recovery", "cumulative_actual"]:
        if col in df_pivot.columns:
            df_pivot[col] = df_pivot[col].round(8)

    logger.info("Final: {} rows", len(df_pivot))
    return df_pivot


def _make_project_code(name: str) -> str:
    """Convert project name to a code: 'Project A' → 'PRJ-A'."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", name).strip()
    parts = cleaned.split()
    if len(parts) >= 2:
        return f"PRJ-{parts[-1].upper()}"
    return cleaned.upper().replace(" ", "-")


def save_staging(df: pd.DataFrame, output_path: str = "data/staging/extracted_progress.parquet") -> Path:
    """Save extracted DataFrame to staging area."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    logger.info("Saved: {} ({} rows, {} cols)", out, len(df), len(df.columns))
    return out


if __name__ == "__main__":
    from app.logger import setup_logging
    setup_logging()

    df = extract_progress_excel("data/raw/use_case.xlsx")
    save_staging(df)
    print(df.head(10).to_string())

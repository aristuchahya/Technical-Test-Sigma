"""Extract schedule data from Primavera P6 exports.

Placeholder for Primavera P6 API integration.
In production, this would connect to Primavera P6 Web Services or read XER/XML exports.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


def extract_primavera(raw_path: str = "data/raw") -> pd.DataFrame:
    """Extract schedule data from Primavera P6 exported files.

    Currently reads from CSV/XLSX exports from P6.
    Future: integrate directly via Primavera P6 API/Web Services.
    """
    p6_files = list(Path(raw_path).glob("p6_*.xlsx")) + list(Path(raw_path).glob("primavera_*.csv"))
    logger.info("Found {} Primavera file(s)", len(p6_files))

    if not p6_files:
        logger.warning("No Primavera export files found — skipping")
        return pd.DataFrame()

    dfs = []
    for f in p6_files:
        try:
            if f.suffix == ".csv":
                df = pd.read_csv(f)
            else:
                df = pd.read_excel(f, engine="openpyxl")
            dfs.append(df)
        except Exception:
            logger.exception("Failed to read {}", f)

    if not dfs:
        return pd.DataFrame()

    combined = pd.concat(dfs, ignore_index=True)
    logger.info("Primavera data extracted: {} rows", len(combined))

    staging_path = Path("data/staging")
    staging_path.mkdir(parents=True, exist_ok=True)
    output = staging_path / "extracted_primavera.parquet"
    combined.to_parquet(output, index=False)

    return combined


if __name__ == "__main__":
    extract_primavera()

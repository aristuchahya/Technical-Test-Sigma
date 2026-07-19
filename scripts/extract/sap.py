"""Extract procurement data from SAP exports.

Placeholder for SAP RFC/BAPI integration.
In production, this would connect to SAP via pyrfc or read SAP-exported CSV/Excel files.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)


def extract_sap(raw_path: str = "data/raw") -> pd.DataFrame:
    """Extract procurement progress data from SAP export files.

    Currently reads from CSV/Excel exports from SAP.
    Future: integrate directly via pyrfc with SAP RFC calls.
    """
    sap_files = list(Path(raw_path).glob("sap_*.csv")) + list(Path(raw_path).glob("sap_*.xlsx"))
    logger.info("Found {} SAP export file(s)", len(sap_files))

    if not sap_files:
        logger.warning("No SAP export files found — skipping")
        return pd.DataFrame()

    dfs = []
    for f in sap_files:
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
    logger.info("SAP data extracted: {} rows", len(combined))

    staging_path = Path("data/staging")
    staging_path.mkdir(parents=True, exist_ok=True)
    output = staging_path / "extracted_sap.parquet"
    combined.to_parquet(output, index=False)

    return combined


if __name__ == "__main__":
    extract_sap()

"""General helper utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def ensure_dir(path: str | Path) -> Path:
    """Ensure a directory exists, creating it if needed."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default when denominator is zero."""
    if denominator == 0:
        return default
    return numerator / denominator


def chunk_list(lst: list[Any], chunk_size: int) -> list[list[Any]]:
    """Split a list into chunks of the given size."""
    return [lst[i : i + chunk_size] for i in range(0, len(lst), chunk_size)]


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parent.parent.parent

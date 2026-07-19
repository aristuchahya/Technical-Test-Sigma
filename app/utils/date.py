"""Date utilities for week calculations."""

from __future__ import annotations

from datetime import date, datetime, timedelta


def get_week_start(week: int, year: int) -> date:
    """Return Monday of the given ISO week."""
    jan4 = date(year, 1, 4)
    monday_of_week1 = jan4 - timedelta(days=jan4.isoweekday() - 1)
    return monday_of_week1 + timedelta(weeks=week - 1)


def get_week_end(week: int, year: int) -> date:
    """Return Sunday of the given ISO week."""
    return get_week_start(week, year) + timedelta(days=6)


def get_current_iso_week() -> tuple[int, int]:
    """Return (ISO week, ISO year) for today."""
    today = date.today()
    iso = today.isocalendar()
    return iso.week, iso.year


def get_report_date(week: int, year: int) -> date:
    """Return the Friday of the given ISO week (typical report date)."""
    return get_week_start(week, year) + timedelta(days=4)

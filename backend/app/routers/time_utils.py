"""Database-agnostic helpers for the date-based time queries.

These replace PostgreSQL-specific ``EXTRACT()`` usage so the same queries
work on SQLite as well. The semantics intentionally match PostgreSQL:

- :func:`iso_week` equals ``EXTRACT(WEEK FROM ...)``, i.e. the ISO-8601
  week number (not the ISO year).
- :func:`year_range` covers the calendar year, as ``EXTRACT(YEAR FROM ...)``
  does.
- :func:`hours_between` equals ``EXTRACT(EPOCH, end - start) / 3600.0``.
"""

from datetime import date, datetime, time, timedelta
from typing import List, Tuple


def year_range(year: int) -> Tuple[datetime, datetime]:
    """Half-open datetime range ``[start, end)`` covering calendar year ``year``."""
    return datetime(year, 1, 1), datetime(year + 1, 1, 1)


def iso_week(start: datetime) -> int:
    """ISO-8601 week number of ``start`` (same value as ``EXTRACT(WEEK FROM ...)``)."""
    return start.isocalendar().week


def iso_week_year_ranges(year: int, week: int) -> List[Tuple[datetime, datetime]]:
    """Half-open datetime ranges covering the days of calendar year ``year``
    whose ISO-8601 week number is ``week``.

    A calendar year can contain the same ISO week number at both its start and
    its end (e.g. calendar year 2025 starts in ISO week 1 of 2025 and ends in
    ISO week 1 of 2026), so the result is a list of 0-2 intervals.
    """
    ranges: List[Tuple[datetime, datetime]] = []
    day = date(year, 1, 1)
    end_of_year = date(year + 1, 1, 1)
    while day < end_of_year:
        if day.isocalendar().week == week:
            start = day
            while day < end_of_year and day.isocalendar().week == week:
                day += timedelta(days=1)
            ranges.append(
                (datetime.combine(start, time.min), datetime.combine(day, time.min))
            )
        else:
            day += timedelta(days=1)
    return ranges


def hours_between(start: datetime, end: datetime) -> float:
    """Hours between two timestamps (``EXTRACT(EPOCH, end - start) / 3600.0``)."""
    return (end - start).total_seconds() / 3600.0

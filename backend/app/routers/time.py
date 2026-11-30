from datetime import date, datetime, timedelta
from typing import Any, Optional

from fastapi import APIRouter, Query
from sqlalchemy import and_, or_
from sqlmodel import select

from app.database.db import SessionDep
from app.database.project import Project
from app.database.time import (
    CreateTime,
    DayTimeEntry,
    DOYTime,
    KWTime,
    ProjectTime,
    Time,
    YearTime,
)
from app.routers.time_utils import (
    hours_between,
    iso_week,
    iso_week_year_ranges,
    year_range,
)

router = APIRouter(prefix="/time", tags=["time"])


def _year_filter(year: int):
    """WHERE clauses matching ``EXTRACT(YEAR FROM Time.start) == year``."""
    start_of_year, start_of_next_year = year_range(year)
    return Time.start >= start_of_year, Time.start < start_of_next_year


def _project_filter(project_ids: Optional[list[int]]):
    """WHERE clauses restricting to the given project IDs (None = all)."""
    if not project_ids:
        return ()
    return (Time.project_id.in_(project_ids),)


# `year` must be >= 1 on every endpoint: `year_range(0)` would raise
# (Python has no year 0) and turn into a 500. "All years" is expressed by
# omitting the parameter, so anything below 1 is rejected with a 422.
@router.get("/")
def read_time(
    session: SessionDep,
    year: Optional[int] = Query(None, ge=1),
    project_ids: Optional[list[int]] = Query(None),
) -> list[Time]:
    query = select(Time)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    time = session.exec(query).all()
    return time


@router.get("/year")
def get_time_by_year(
    session: SessionDep,
    year: Optional[int] = Query(None, ge=1),
    project_ids: Optional[list[int]] = Query(None),
) -> list[YearTime]:
    query = select(Time.start, Time.end)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    totals = {}
    for start, end in session.exec(query).all():
        totals[start.year] = totals.get(start.year, 0.0) + hours_between(start, end)

    return [
        YearTime(year=y, total_time=total_time)
        for y, total_time in sorted(totals.items(), reverse=True)
    ]


@router.get("/calendar_week")
def get_time_by_calendar_week(
    session: SessionDep,
    year: Optional[int] = Query(None, ge=1),
    project_ids: Optional[list[int]] = Query(None),
) -> list[KWTime]:
    # Groups use the calendar year (EXTRACT(YEAR) semantics) combined with the
    # ISO week number, so e.g. 2025-12-29 (ISO week 1 of 2026) is grouped as
    # (2025, 1), exactly like the previous EXTRACT-based query.
    query = select(Time.start, Time.end)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    totals = {}
    for start, end in session.exec(query).all():
        key = (start.year, iso_week(start))
        totals[key] = totals.get(key, 0.0) + hours_between(start, end)

    return [
        KWTime(year=y, calendar_week=week, total_time=total_time)
        for (y, week), total_time in sorted(totals.items(), reverse=True)
    ]


@router.get("/day_of_year")
def get_time_by_day_of_year(
    session: SessionDep,
    year: Optional[int] = Query(None, ge=1),
    project_ids: Optional[list[int]] = Query(None),
) -> list[DOYTime]:
    query = select(Time.start, Time.end)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    totals = {}
    for start, end in session.exec(query).all():
        key = (start.year, start.timetuple().tm_yday)
        totals[key] = totals.get(key, 0.0) + hours_between(start, end)

    return [
        DOYTime(year=y, day_of_year=day, total_time=total_time)
        for (y, day), total_time in sorted(totals.items(), reverse=True)
    ]


def _day_time_entry(entry: Time) -> DayTimeEntry:
    return DayTimeEntry(
        id=entry.id,
        project_id=entry.project_id,
        start=entry.start,
        end=entry.end,
        description=entry.description,
        total_time=hours_between(entry.start, entry.end),
    )


@router.get("/day")
def read_time_by_day(
    session: SessionDep,
    year: Optional[int] = Query(None, ge=1),
    day_of_year: Optional[int] = None,
    project_ids: Optional[list[int]] = Query(None),
) -> list[DayTimeEntry]:
    # Earliest start first, so a day's entries read top-to-bottom in the
    # order they were worked (the day-detail table relies on this order).
    query = select(Time).order_by(Time.start)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    if day_of_year is not None and year is not None:
        days_in_year = (date(year + 1, 1, 1) - date(year, 1, 1)).days
        if not 1 <= day_of_year <= days_in_year:
            return []
        day_start = datetime(year, 1, 1) + timedelta(days=day_of_year - 1)
        query = query.where(
            Time.start >= day_start, Time.start < day_start + timedelta(days=1)
        )
    elif day_of_year is not None:
        # The requested day recurs once per year, so without a year it cannot
        # be expressed as a single date range; filter in Python instead.
        entries = [
            entry
            for entry in session.exec(query).all()
            if entry.start.timetuple().tm_yday == day_of_year
        ]
        return [_day_time_entry(entry) for entry in entries]

    return [_day_time_entry(entry) for entry in session.exec(query).all()]


def _project_totals(rows) -> list[ProjectTime]:
    totals = {}
    for row in rows:
        key = (row.project_id, row.project_name, row.project_nr)
        totals[key] = totals.get(key, 0.0) + hours_between(row.start, row.end)

    return [
        ProjectTime(
            project_id=project_id,
            project_name=project_name,
            project_nr=project_nr,
            total_time=total_time,
        )
        for (project_id, project_name, project_nr), total_time in sorted(
            totals.items(), key=lambda item: item[0][0]
        )
    ]


@router.get("/project")
def read_time_by_project(
    session: SessionDep,
    calendar_week: Optional[int] = None,
    year: Optional[int] = Query(None, ge=1),
    project_ids: Optional[list[int]] = Query(None),
) -> list[ProjectTime]:
    query = select(
        Project.id.label("project_id"),
        Project.name.label("project_name"),
        Project.project_nr,
        Time.start,
        Time.end,
    ).join(Project, Project.id == Time.project_id)

    if year is not None:
        query = query.where(*_year_filter(year))
    query = query.where(*_project_filter(project_ids))

    if calendar_week is not None:
        if year is not None:
            # The same ISO week number can occur at the start and the end of a
            # calendar year (belonging to two different ISO years), so the
            # week matches up to two date ranges.
            ranges = iso_week_year_ranges(year, calendar_week)
            if not ranges:
                return []
            query = query.where(
                or_(
                    *(
                        and_(Time.start >= start, Time.start < end)
                        for start, end in ranges
                    )
                )
            )
        else:
            # The requested week recurs once per year, so without a year it
            # cannot be expressed as a single date range; filter in Python.
            rows = [
                row
                for row in session.exec(query).all()
                if iso_week(row.start) == calendar_week
            ]
            return _project_totals(rows)

    return _project_totals(session.exec(query).all())


@router.post("/")
def create_time(time: CreateTime, session: SessionDep) -> Time:
    db_time = Time(**time.model_dump())
    session.add(db_time)
    session.commit()
    session.refresh(db_time)
    return db_time


@router.put("/{time_id}")
def update_time(time_id: int, time: CreateTime, session: SessionDep) -> Any:
    # Any: returns the entry, or an error dict (200 + {"error": ...}
    # convention used across this API).
    db_time = session.get(Time, time_id)

    if not db_time:
        return {"error": "Time entry not found"}

    for key, value in time.model_dump().items():
        setattr(db_time, key, value)

    session.add(db_time)
    session.commit()
    session.refresh(db_time)
    return db_time


@router.delete("/")
def delete_time(time_id: int, session: SessionDep):
    time = session.get(Time, time_id)

    if not time:
        return {"error": "Time entry not found"}

    session.delete(time)
    session.commit()
    return {"message": "Time entry deleted successfully"}

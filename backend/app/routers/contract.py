from fastapi import APIRouter
from sqlmodel import select

from app.database.contract import WeeklyHours
from app.database.db import SessionDep
from app.database.time import Time
from app.routers.time_utils import iso_week

router = APIRouter(prefix="/contracts", tags=["contracts"])


@router.get("/weekly_hours")
def get_weekly_hours(session: SessionDep) -> list[WeeklyHours]:
    # Check which weeks have time entries and return the hours for those weeks
    weeks = {
        (start.year, iso_week(start))
        for start in session.exec(select(Time.start)).all()
    }

    # TODO: adjust daily hours based on free time entires and get daily hours from .env
    return [
        WeeklyHours(
            year=year,
            calendar_week=week,
            daily_hours=8.6,
            days=5.0 if week != 11 else 4.0,
        )
        for year, week in sorted(weeks, reverse=True)
    ]

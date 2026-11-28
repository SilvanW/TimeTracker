from fastapi import APIRouter
from sqlmodel import select

from app.database.db import SessionDep
from app.database.project import Project
from app.database.time import Time
from app.routers.time_utils import hours_between, iso_week

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/calendar_week/")
def get_calendar_week_overview(session: SessionDep):
    # Group by ISO week number only (as before), so the same week number in
    # different years is merged into a single entry.
    query = select(Time.start, Time.end).join(Project, Project.id == Time.project_id)

    totals = {}
    for start, end in session.exec(query).all():
        week = iso_week(start)
        totals[week] = totals.get(week, 0.0) + hours_between(start, end)

    return [{"duration": total, "week": week} for week, total in sorted(totals.items())]

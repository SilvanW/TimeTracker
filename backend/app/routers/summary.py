"""LLM-powered summaries of a week's time entry descriptions.

Sends all descriptions of a calendar week to an OpenAI-compatible chat
endpoint (e.g. a local LM Studio instance) configured via environment
variables:

- ``LLM_API_URL``  base URL of the API, default ``http://localhost:1234/v1``
- ``LLM_MODEL``    model id to request (required)
- ``LLM_API_KEY``  optional, sent as a Bearer token when set

The prompt template lives in ``app/prompts/week_summary.txt`` so it can be
adjusted without touching code; its ``{comments}`` placeholder is replaced
with the week's entries.
"""

import os
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import and_, or_
from sqlmodel import select

from app.database.db import SessionDep
from app.database.project import Project
from app.database.time import Time
from app.routers.time_utils import hours_between, iso_week_year_ranges

router = APIRouter(prefix="/summary", tags=["summary"])

# ``parents[1]`` is the ``app`` package: backend/app/prompts/week_summary.txt.
PROMPT_FILE = Path(__file__).resolve().parents[1] / "prompts" / "week_summary.txt"

# Local models can be slow to answer, so be generous with the timeout.
LLM_TIMEOUT_SECONDS = 120.0


class WeekSummaryRequest(BaseModel):
    # ISO week numbers are 1-53; the (year, week) pair selects the week.
    year: int = Field(ge=1)
    calendar_week: int = Field(ge=1, le=53)
    project_ids: Optional[list[int]] = None


class WeekSummary(BaseModel):
    year: int
    calendar_week: int
    summary: str


def _entry_line(entry: Time, project_name: str) -> str:
    """Format one time entry as a single comment line for the prompt."""
    start = entry.start
    end = entry.end
    # Show the end date too when the entry crosses midnight.
    end_part = f"{end:%H:%M}" if end.date() == start.date() else f"{end:%Y-%m-%d %H:%M}"
    hours = hours_between(start, end)
    # ``entry.description`` is guaranteed non-blank by the caller.
    return (
        f"[{project_name}] {start:%Y-%m-%d %H:%M}-{end_part} "
        f"({hours:.1f} h) :: {entry.description.strip()}"
    )


def build_prompt(comments: list[tuple[Time, str]]) -> str:
    """Fill the prompt template with the given ``(entry, project_name)`` lines.

    ``{comments}`` is a plain string replacement, so the template may contain
    any other braces without breaking.
    """
    template = PROMPT_FILE.read_text(encoding="utf-8")
    lines = [_entry_line(entry, project_name) for entry, project_name in comments]
    return template.replace("{comments}", "\n".join(lines))


def call_llm(prompt: str) -> str:
    """Send ``prompt`` to the configured OpenAI-compatible endpoint.

    Raises HTTPException (502/503) with a user-presentable message when the
    endpoint is not configured, unreachable, or answers unexpectedly.
    """
    base_url = os.getenv("LLM_API_URL", "http://localhost:1234/v1").rstrip("/")
    model = os.getenv("LLM_MODEL")
    if not model:
        raise HTTPException(
            status_code=503,
            detail=(
                "LLM_MODEL environment variable is not set; set it to the "
                "model id served by your LLM instance"
            ),
        )

    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("LLM_API_KEY")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        with httpx.Client(timeout=LLM_TIMEOUT_SECONDS) as client:
            response = client.post(
                f"{base_url}/chat/completions",
                json={
                    "model": model,
                    "temperature": 0.3,
                    "messages": [{"role": "user", "content": prompt}],
                },
                headers=headers,
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not reach the LLM endpoint at {base_url}: {exc}",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"LLM endpoint returned status {response.status_code}: "
            f"{response.text[:200]}",
        )

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Unexpected response format from the LLM endpoint",
        ) from exc

    return content.strip()


def normalize_summary(text: str) -> str:
    """Flatten tiny-model output that ignores the one-line instruction:
    collapse line breaks/extra whitespace and drop a trailing period."""
    text = " ".join(text.split())
    if text.endswith("."):
        text = text[:-1]
    return text


@router.post("/week")
def summarize_week(body: WeekSummaryRequest, session: SessionDep) -> WeekSummary:
    ranges = iso_week_year_ranges(body.year, body.calendar_week)
    if not ranges:
        raise HTTPException(
            status_code=404,
            detail=f"Calendar year {body.year} does not contain week {body.calendar_week}",
        )

    # Earliest first, so the comments read chronologically.
    query = (
        select(Time, Project.name)
        .join(Project, Project.id == Time.project_id)
        .order_by(Time.start)
        .where(
            or_(*(and_(Time.start >= start, Time.start < end) for start, end in ranges))
        )
    )
    if body.project_ids:
        query = query.where(Time.project_id.in_(body.project_ids))

    comments = [
        (entry, project_name)
        for entry, project_name in session.exec(query).all()
        if entry.description is not None and entry.description.strip() != ""
    ]
    if not comments:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No time descriptions found for week {body.calendar_week} "
                f"of {body.year}"
            ),
        )

    summary = normalize_summary(call_llm(build_prompt(comments)))
    return WeekSummary(
        year=body.year, calendar_week=body.calendar_week, summary=summary
    )

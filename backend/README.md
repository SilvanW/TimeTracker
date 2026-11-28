# Backend

Start the backend using the following command in dev mode

```shell
uv run fastapi dev app/main.py
```

## Testing

A pytest suite in `tests/` covers the CRUD endpoints (projects, project budgets, time entries, working hours) plus the root and OpenAPI endpoints. It runs against an in-memory SQLite database with a fresh schema per test, so no running database is required.

```shell
uv run pytest
```

The aggregation endpoints (`GET /time/?year=`, `/time/year`, `/time/calendar_week`, `/time/day_of_year`, `/time/day`, `/time/project`, `/analytics/calendar_week/`, `/contracts/weekly_hours`) use Postgres-specific `EXTRACT()` SQL and are not covered by this SQLite-based suite.

## Database Migration

Create a new migration script using the following command.

```shell
alembic revision -m "create account table"
```

Write the migration scirpt in the newly generated script under `alembic/versions`

Run the migration script

```shell
alembic upgrade head
```

Undo the migration

```shell
alembic downgrade base
```

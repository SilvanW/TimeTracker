# TimeTracker

Simple time tracking application for local deployment.

## Development

### Prerequisites

- [Docker](https://www.docker.com/) (for Postgres)
- [uv](https://docs.astral.sh/uv/) (for the Python backend)
- [pnpm](https://pnpm.io/) (or npm) for the frontend

### 1. Start Postgres

```bash
docker compose up -d postgres
```

Postgres is then reachable at `localhost:5433`.

A second, disposable `test_postgres` instance is available for development and
testing:

```bash
docker compose up -d test_postgres
```

It is reachable at `localhost:5434`.

### 2. Configure the environment

The backend and the alembic migrations read the `.env` file at the project root.
For local development, `POSTGRES_URL` must point at the host-mapped port of the
docker container you want to use (adjust the password to match
`POSTGRES_PASSWORD`):

```env
POSTGRES_URL=postgresql+psycopg2://postgres:your_password@localhost:5433/postgres
```

To use the `test_postgres` instance instead, point at `localhost:5434`.

> When deploying with `docker compose`, use `postgresql+psycopg2://postgres:your_password@postgres:5432/postgres` instead.

The optional weekly LLM summary uses an OpenAI-compatible chat endpoint (by
default a local [LM Studio](https://lmstudio.ai/) instance). To enable it, add
to `.env`:

```env
LLM_API_URL=http://localhost:1234/v1
LLM_MODEL=your-model-id
```

`LLM_MODEL` must be the model id your LLM instance serves (for LM Studio, see
its developer tab). `LLM_API_KEY` is optional and only sent when set. When the
backend runs in `docker compose`, point `LLM_API_URL` at the host instead, e.g.
`http://host.docker.internal:1234/v1`. The prompt is editable in
`backend/app/prompts/week_summary.txt` — its `{comments}` placeholder receives
the week's time entries.

### 3. Start the backend

```bash
cd backend
uv sync
uv run fastapi dev app/main.py
```

The API then runs at [http://localhost:8000](http://localhost:8000) (interactive docs at `/docs`).
Tables are created automatically on startup.

To apply database migrations instead (or in addition):

```bash
uv run alembic upgrade head
```

### 4. Start the frontend

The frontend talks to the backend via `NEXT_PUBLIC_API_BASE` (default:
`https://localhost/api`, the nginx deployment route). For development, create a
file `frontend/.env.local` with:

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

Then start the dev server:

```bash
cd frontend
pnpm install
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) in the browser.

## MVP Features

- [x] Project Based Time
- [x] Manual time tracking with start, end and project
- [x] Calendar week overview broken down by project
- [x] Detail view filtered by project and calendar week
- [x] In the detail view, separate hours, time, and date for better readability
- [x] define expected calendar week time target for comparison
- [x] year in overview
- [x] overview of single day
- [x] add description per day
- [x] llm call to get short summary of week based on description
- [x] Block overlapping time ingest by the time span of input

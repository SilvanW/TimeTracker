# CHANGELOG

## Version 0.2.0

- Entirely new frontend (Next.js/React) and new backend (FastAPI/Postgres) — the 0.1.0 NodeRed MVP is fully replaced
- Overview dashboard: calendar-week table per year, days of the selected week, entries of the selected day, and the week's time per project — all sortable, filterable by year and project, with the year's total hours shown
- Add time manually (start/end) or by pasting ranges like "6:10-7:15 8-8:30 13-17:45" — parsed ranges are editable before saving
- Block new time spans that overlap already recorded time (checked across all projects)
- Block entries that would push a project over its budget (per-year or all-time budgets)
- Edit and delete time entries in the day detail view
- Projects page: per-project totals for a selected year or all years, with budget management
- Working hours page: manage effective-date working-hours percentages; color-coded actual vs. expected hours in the week/day views
- LLM-generated one-line weekly summary from the entries' descriptions (any OpenAI-compatible endpoint, editable prompt)
- Light/dark theme toggle, tab navigation, and confirm dialogs for destructive actions
- Docker Compose deployment: Postgres, backend, frontend, and nginx (HTTPS)

## Version 0.1.0

- Simple MVP using NodeRed and Postgres

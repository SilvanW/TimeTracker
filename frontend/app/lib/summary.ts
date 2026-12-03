import { apiFetch } from "./api";

export type WeekSummaryResponse = {
  year: number;
  calendar_week: number;
  summary: string;
};

// Asks the backend to summarize all time entry descriptions of the given
// calendar week via the configured LLM (LM Studio / OpenAI-compatible API).
export function fetchWeekSummary(
  year: number,
  calendarWeek: number,
  projectIds: number[],
): Promise<WeekSummaryResponse> {
  return apiFetch<WeekSummaryResponse>("/summary/week", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      year,
      calendar_week: calendarWeek,
      project_ids: projectIds,
    }),
  });
}

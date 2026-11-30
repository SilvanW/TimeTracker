import { apiFetch } from "./api";

export type ProjectBudget = {
  id: number;
  project_id: number;
  // null = total budget across all years
  year: number | null;
  time_budget_hours: number;
  budget_source: string | null;
};

export function fetchProjectBudgets(): Promise<ProjectBudget[]> {
  return apiFetch<ProjectBudget[]>("/projects/budgets");
}

// The budget that applies when adding time in `year` for a project: a
// budget for that exact year takes precedence, otherwise the total budget
// (year null). Returns null when neither exists.
export function budgetForEntryYear(
  budgets: ProjectBudget[],
  projectId: number,
  year: number,
): { hours: number; scope: "year" | "total" } | null {
  const projectBudgets = budgets.filter((b) => b.project_id === projectId);

  const yearly = projectBudgets.find((b) => b.year === year);
  if (yearly) return { hours: yearly.time_budget_hours, scope: "year" };

  const total = projectBudgets.find((b) => b.year === null);
  if (total) return { hours: total.time_budget_hours, scope: "total" };

  return null;
}

// Budget hours that apply for `year` (0 = all years), or null when none is
// defined. For a specific year that is the budget stored for that year. For
// "all years" the total budget (year null) applies; when there is no total
// budget, the yearly budgets are summed so they still show up in the
// all-years view.
export function budgetHoursForScope(
  budgets: ProjectBudget[],
  projectId: number,
  year: number,
): number | null {
  const projectBudgets = budgets.filter((b) => b.project_id === projectId);

  if (year !== 0) {
    const budget = projectBudgets.find((b) => b.year === year);
    return budget ? budget.time_budget_hours : null;
  }

  const total = projectBudgets.find((b) => b.year === null);
  if (total) return total.time_budget_hours;

  const yearly = projectBudgets.filter((b) => b.year !== null);
  if (yearly.length === 0) return null;
  return yearly.reduce((sum, b) => sum + b.time_budget_hours, 0);
}

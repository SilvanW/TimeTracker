// 12.5 -> "12.50" ("" for missing/invalid values)
export function formatHours(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "";
  return value.toFixed(2);
}

// 1.5 -> "+1.50", -1.5 -> "-1.50"
export function formatSigned(value: number): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}`;
}

// German short weekday names, indexed by Date.getUTCDay() (0=Sunday..6=Saturday).
const WEEKDAY_SHORT = ["So.", "Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa."];

// A UTC date as "Fr. 27.11.2026" — short weekday + dotted day.month.year.
export function formatDay(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${WEEKDAY_SHORT[date.getUTCDay()]} ${pad(date.getUTCDate())}.${pad(
    date.getUTCMonth() + 1,
  )}.${date.getUTCFullYear()}`;
}

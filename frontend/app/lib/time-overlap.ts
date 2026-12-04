// A stored time entry as returned by GET /time/, reduced to the fields the
// overlap check needs.
export type StoredTime = {
  id: number;
  project_id: number;
  start: string; // ISO datetime, e.g. "2026-03-04T09:15:00"
  end: string;
};

// A time span as epoch milliseconds.
export type TimeSpan = { start: number; end: number };

// True when two spans share at least one instant. Touching endpoints (one
// ends exactly when the other starts) do not overlap.
export function spansOverlap(a: TimeSpan, b: TimeSpan): boolean {
  return a.start < b.end && a.end > b.start;
}

// The stored entries that overlap at least one of the input spans (stored
// order, no duplicates). Input spans with end <= start are ignored.
export function overlappingEntries(
  spans: TimeSpan[],
  stored: StoredTime[],
): StoredTime[] {
  const validSpans = spans.filter((span) => span.end > span.start);
  if (validSpans.length === 0) return [];
  return stored.filter((entry) => {
    const span: TimeSpan = {
      start: new Date(entry.start).getTime(),
      end: new Date(entry.end).getTime(),
    };
    if (Number.isNaN(span.start) || Number.isNaN(span.end)) return false;
    return validSpans.some((input) => spansOverlap(input, span));
  });
}

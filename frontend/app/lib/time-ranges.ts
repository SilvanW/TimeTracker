export type TimeEntry = { start: string; end: string };

// Extract time ranges (e.g. "6:10-7:15 8-8:30 13-17:45") as "HH:MM" pairs.
// Minutes are optional on both sides — "8" is read as "08:00".
export function parseTimeRanges(input: string): TimeEntry[] {
  const pad = (n: number) => String(n).padStart(2, "0");
  const ranges: TimeEntry[] = [];
  const pattern = /(\d{1,2})(?::(\d{2}))?\s*[-–—]\s*(\d{1,2})(?::(\d{2}))?/g;
  let match: RegExpExecArray | null;
  while ((match = pattern.exec(input)) !== null) {
    const startHour = Number(match[1]);
    const startMinute = match[2] === undefined ? 0 : Number(match[2]);
    const endHour = Number(match[3]);
    const endMinute = match[4] === undefined ? 0 : Number(match[4]);
    if (startHour > 23 || startMinute > 59 || endHour > 23 || endMinute > 59) {
      continue;
    }
    ranges.push({
      start: `${pad(startHour)}:${pad(startMinute)}`,
      end: `${pad(endHour)}:${pad(endMinute)}`,
    });
  }
  return ranges;
}

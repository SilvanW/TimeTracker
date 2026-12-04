import { describe, expect, it } from "vitest";
import {
  overlappingEntries,
  spansOverlap,
  type StoredTime,
  type TimeSpan,
} from "./time-overlap";

const t = (iso: string) => new Date(iso).getTime();
const span = (start: string, end: string): TimeSpan => ({
  start: t(start),
  end: t(end),
});
const entry = (id: number, start: string, end: string): StoredTime => ({
  id,
  project_id: 1,
  start,
  end,
});

describe("spansOverlap", () => {
  it("detects a partial overlap", () => {
    expect(
      spansOverlap(
        span("2026-03-04T09:00:00", "2026-03-04T10:00:00"),
        span("2026-03-04T09:30:00", "2026-03-04T10:30:00"),
      ),
    ).toBe(true);
  });

  it("detects containment in both directions", () => {
    const outer = span("2026-03-04T09:00:00", "2026-03-04T12:00:00");
    const inner = span("2026-03-04T10:00:00", "2026-03-04T11:00:00");
    expect(spansOverlap(outer, inner)).toBe(true);
    expect(spansOverlap(inner, outer)).toBe(true);
  });

  it("detects an identical span", () => {
    expect(
      spansOverlap(
        span("2026-03-04T09:00:00", "2026-03-04T10:00:00"),
        span("2026-03-04T09:00:00", "2026-03-04T10:00:00"),
      ),
    ).toBe(true);
  });

  it("treats touching endpoints as not overlapping", () => {
    const morning = span("2026-03-04T09:00:00", "2026-03-04T10:00:00");
    const afternoon = span("2026-03-04T10:00:00", "2026-03-04T11:00:00");
    expect(spansOverlap(morning, afternoon)).toBe(false);
    expect(spansOverlap(afternoon, morning)).toBe(false);
  });

  it("detects an overlap across a day boundary", () => {
    expect(
      spansOverlap(
        span("2026-03-04T23:00:00", "2026-03-05T01:00:00"),
        span("2026-03-05T00:30:00", "2026-03-05T02:00:00"),
      ),
    ).toBe(true);
  });

  it("returns false for disjoint spans", () => {
    expect(
      spansOverlap(
        span("2026-03-04T09:00:00", "2026-03-04T10:00:00"),
        span("2026-03-04T11:00:00", "2026-03-04T12:00:00"),
      ),
    ).toBe(false);
  });
});

describe("overlappingEntries", () => {
  const stored = [
    entry(1, "2026-03-04T09:00:00", "2026-03-04T10:00:00"),
    entry(2, "2026-03-04T13:00:00", "2026-03-04T17:45:00"),
    entry(3, "2026-03-05T08:00:00", "2026-03-05T09:00:00"),
  ];

  it("returns the entries that overlap any input span", () => {
    expect(
      overlappingEntries(
        [span("2026-03-04T09:30:00", "2026-03-04T10:30:00")],
        stored,
      ),
    ).toEqual([stored[0]]);
  });

  it("finds overlaps for each of several input spans", () => {
    expect(
      overlappingEntries(
        [
          span("2026-03-04T09:30:00", "2026-03-04T10:30:00"),
          span("2026-03-04T14:00:00", "2026-03-04T15:00:00"),
        ],
        stored,
      ),
    ).toEqual([stored[0], stored[1]]);
  });

  it("does not report touching spans", () => {
    expect(
      overlappingEntries(
        [span("2026-03-04T10:00:00", "2026-03-04T11:00:00")],
        stored,
      ),
    ).toEqual([]);
  });

  it("ignores input spans with end <= start", () => {
    expect(
      overlappingEntries(
        [
          span("2026-03-04T10:00:00", "2026-03-04T09:00:00"),
          span("2026-03-04T09:00:00", "2026-03-04T09:00:00"),
        ],
        stored,
      ),
    ).toEqual([]);
  });

  it("returns [] when nothing overlaps", () => {
    expect(
      overlappingEntries(
        [span("2026-03-04T11:00:00", "2026-03-04T12:00:00")],
        stored,
      ),
    ).toEqual([]);
  });

  it("finds an overnight entry that started the previous day", () => {
    const overnight = entry(9, "2026-03-04T23:00:00", "2026-03-05T01:00:00");
    expect(
      overlappingEntries(
        [span("2026-03-05T00:30:00", "2026-03-05T00:45:00")],
        [overnight],
      ),
    ).toEqual([overnight]);
  });
});

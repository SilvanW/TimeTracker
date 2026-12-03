import { describe, expect, it } from "vitest";
import { parseTimeRanges } from "./time-ranges";

describe("parseTimeRanges", () => {
  it("parses the mixed H:MM / bare-hour format", () => {
    expect(
      parseTimeRanges("6:10-7:15 8-8:30 8:45-9:05 9:25-11:45 13-17:45"),
    ).toEqual([
      { start: "06:10", end: "07:15" },
      { start: "08:00", end: "08:30" },
      { start: "08:45", end: "09:05" },
      { start: "09:25", end: "11:45" },
      { start: "13:00", end: "17:45" },
    ]);
  });

  it("parses the classic H:MM-HH:MM format", () => {
    expect(parseTimeRanges("4:45-7:40 10:30-12:15")).toEqual([
      { start: "04:45", end: "07:40" },
      { start: "10:30", end: "12:15" },
    ]);
  });

  it("treats bare hours as :00 on both sides", () => {
    expect(parseTimeRanges("8-9 13-17")).toEqual([
      { start: "08:00", end: "09:00" },
      { start: "13:00", end: "17:00" },
    ]);
  });

  it("accepts en dash and em dash as separators", () => {
    expect(parseTimeRanges("6:10–7:15 8-8:30 9:25—11:45")).toEqual([
      { start: "06:10", end: "07:15" },
      { start: "08:00", end: "08:30" },
      { start: "09:25", end: "11:45" },
    ]);
  });

  it("tolerates extra whitespace around the separator and between ranges", () => {
    expect(parseTimeRanges("  6:10  -  7:15\n   8 - 8:30  ")).toEqual([
      { start: "06:10", end: "07:15" },
      { start: "08:00", end: "08:30" },
    ]);
  });

  it("returns an empty list for input without time ranges", () => {
    expect(parseTimeRanges("")).toEqual([]);
    expect(parseTimeRanges("noon")).toEqual([]);
  });

  it("skips ranges with invalid hours or minutes", () => {
    expect(parseTimeRanges("24-25 9:75-10:00")).toEqual([]);
    expect(parseTimeRanges("24-25 10:30-11:00")).toEqual([
      { start: "10:30", end: "11:00" },
    ]);
  });

  it("keeps ranges where the end is before the start (the UI blocks submitting them)", () => {
    expect(parseTimeRanges("9-8:30")).toEqual([
      { start: "09:00", end: "08:30" },
    ]);
  });
});

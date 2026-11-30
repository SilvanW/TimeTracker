"use client";

import { useEffect, useId, useMemo, useState } from "react";
import { apiFetch, withProjectIds } from "../lib/api";
import { Select } from "./ui/input";

// Stable identity so the fetch effect below does not re-run on every render
// when no project filtering applies.
const NO_PROJECTS: number[] = [];

type YearFilterProps = {
  value: number;
  onChange: (value: number) => void;
  label?: string;
  projectIds?: number[];
};

// Year dropdown fed by /time/year so it only lists years that actually have
// data (scoped to the given projects when set). 0 = all years.
export function YearFilter({
  value,
  onChange,
  label = "Year",
  projectIds = NO_PROJECTS,
}: YearFilterProps) {
  const id = useId();
  const [years, setYears] = useState<number[]>([]);

  useEffect(() => {
    let cancelled = false;
    apiFetch<{ year: number }[]>(withProjectIds("/time/year", projectIds))
      .then((json) => {
        if (!cancelled) setYears((json ?? []).map((row) => row.year));
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [projectIds]);

  // Keep the current year selectable even if it dropped out of the list
  // (its data was deleted, or a project filter hid it) so the controlled
  // select never renders blank.
  const options = useMemo(() => {
    const list =
      years.includes(value) || value === 0 ? [...years] : [...years, value];
    return list.sort((a, b) => b - a);
  }, [years, value]);

  return (
    <div className="flex items-center gap-2">
      <label htmlFor={id} className="text-sm text-ink-2">
        {label}
      </label>
      <Select
        id={id}
        value={String(value)}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-24"
      >
        <option value="0">(all)</option>
        {options.map((year) => (
          <option key={year} value={String(year)}>
            {year}
          </option>
        ))}
      </Select>
    </div>
  );
}

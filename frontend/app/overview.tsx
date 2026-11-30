import { useEffect, useState, useMemo, useRef, type ReactNode } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  ColumnDef,
  SortingState,
} from "@tanstack/react-table";
import { apiFetch, withProjectIds } from "./lib/api";
import { cn } from "./lib/cn";
import { Card, CardHeader } from "./components/ui/card";
import { DataTable } from "./components/ui/data-table";
import { formatHours, formatSigned } from "./lib/format";
import {
  fetchWorkingHoursTargets,
  weekTargetHours,
  type WorkingHoursTarget,
} from "./lib/targets";

// The backend returns exactly these 3 fields per calendar week.
type KWTime = { year: number; calendar_week: number; total_time: number };

type CalendarWeekProps = {
  year: number;
  calendarWeek: number;
  onYearChange: (value: number) => void;
  onCalendarWeekChange: (value: number) => void;
  onDefaultSelect?: (year: number, calendarWeek: number) => void;
  refreshKey: number;
  projectIds: number[];
  applyYearKey?: number;
};

export function CalendarWeekTable({
  year,
  calendarWeek,
  onYearChange,
  onCalendarWeekChange,
  onDefaultSelect,
  refreshKey,
  projectIds,
  applyYearKey = 0,
}: CalendarWeekProps) {
  const [data, setData] = useState<KWTime[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [debouncedYear, setDebouncedYear] = useState<number>(year);
  const [targets, setTargets] = useState<WorkingHoursTarget[]>([]);
  const debounceTimeout = useRef<NodeJS.Timeout | null>(null);
  const appliedDefaultRef = useRef(false);

  useEffect(() => {
    fetchWorkingHoursTargets()
      .then(setTargets)
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const url = withProjectIds(
      debouncedYear > 0
        ? `/time/calendar_week?year=${debouncedYear}`
        : "/time/calendar_week",
      projectIds,
    );
    apiFetch<KWTime[]>(url)
      .then((json) => {
        setData(json);
        setLoading(false);
        if (
          !appliedDefaultRef.current &&
          Array.isArray(json) &&
          json.length > 0
        ) {
          appliedDefaultRef.current = true;
          onDefaultSelect?.(json[0].year, json[0].calendar_week);
        }
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to fetch data");
        setLoading(false);
      });
  }, [debouncedYear, refreshKey, projectIds]);

  useEffect(() => {
    if (debounceTimeout.current) clearTimeout(debounceTimeout.current);
    debounceTimeout.current = setTimeout(() => {
      setDebouncedYear(year);
    }, 500);
    return () => {
      if (debounceTimeout.current) clearTimeout(debounceTimeout.current);
    };
  }, [year]);

  // applyYearKey > 0 means the user pressed Enter in the year filter: skip
  // the debounce and fetch immediately.
  const yearRef = useRef(year);
  yearRef.current = year;
  useEffect(() => {
    if (applyYearKey === 0) return;
    if (debounceTimeout.current) clearTimeout(debounceTimeout.current);
    setDebouncedYear(yearRef.current);
  }, [applyYearKey]);

  const columns = useMemo<ColumnDef<KWTime>[]>(() => {
    const cols: ColumnDef<KWTime>[] = [
      {
        accessorKey: "year",
        header: "Year",
      },
      {
        accessorKey: "calendar_week",
        header: "Week",
      },
      {
        accessorKey: "total_time",
        header: "Total time",
        cell: (info) => formatHours(Number(info.getValue())),
      },
    ];

    // The working-hours target applies to all of the user's work, so the
    // difference column is hidden while a project filter is active.
    if (projectIds.length === 0) {
      cols.push({
        id: "time_diff",
        accessorFn: (row) => {
          const target = weekTargetHours(
            targets,
            row?.year,
            row?.calendar_week,
          );
          return target === null ? null : Number(row?.total_time) - target;
        },
        header: "Difference",
        cell: (info) => {
          const row = info.row.original;
          const target = weekTargetHours(
            targets,
            row?.year,
            row?.calendar_week,
          );
          if (target === null) return "—";
          const diff = Number(row?.total_time) - target;
          return (
            <span
              className={cn(
                "font-semibold",
                diff >= 0
                  ? "text-emerald-700 dark:text-emerald-400"
                  : "text-red-700 dark:text-red-400",
              )}
            >
              {formatSigned(diff)}
            </span>
          );
        },
      });
    }

    // Safety net: the backend is expected to return only the known fields
    // above, but any unexpected extra field is still rendered as a plain
    // column (raw key as header, raw value as cell).
    if (data.length > 0) {
      const knownKeys = ["year", "calendar_week", "total_time"];
      for (const key of Object.keys(data[0])) {
        if (knownKeys.includes(key)) continue;
        cols.push({
          accessorKey: key as keyof KWTime,
          header: key,
          cell: (info) => info.getValue() as ReactNode,
        });
      }
    }

    return cols;
  }, [data, targets, projectIds]);

  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const handleRowClick = (row: any) => {
    // row is a TanStack Row model — the actual data lives on row.original
    const original = row.original;
    onYearChange(original.year);
    onCalendarWeekChange(original.calendar_week);
  };

  return (
    <Card>
      <CardHeader title="Calendar weeks" />
      {/* Cap = viewport height minus the page chrome (sticky header 3.5rem,
          main padding 1.5rem, page header 4.75rem, card header 2.75rem) and
          a 2rem bottom gap — the same margin as the left side (lg:px-8) — so
          the table uses the entire vertical space when there are enough
          weeks; with fewer it stays content-sized. */}
      <DataTable
        table={table}
        loading={loading}
        error={error}
        maxHeight="calc(100vh - 14.5rem)"
        isRowSelected={(row) =>
          row.original.year === year &&
          row.original.calendar_week === calendarWeek
        }
        onRowClick={handleRowClick}
        emptyMessage="No data found."
      />
    </Card>
  );
}

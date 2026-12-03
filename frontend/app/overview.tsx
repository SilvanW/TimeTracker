import {
  useCallback,
  useEffect,
  useState,
  useMemo,
  useRef,
  type MouseEvent,
  type ReactNode,
} from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  ColumnDef,
  SortingState,
} from "@tanstack/react-table";
import { apiFetch, withProjectIds } from "./lib/api";
import { cn } from "./lib/cn";
import { Button } from "./components/ui/button";
import { Card, CardHeader } from "./components/ui/card";
import { DataTable } from "./components/ui/data-table";
import { Spinner } from "./components/ui/state-view";
import { Modal } from "./components/modal";
import { formatHours, formatSigned } from "./lib/format";
import { fetchWeekSummary } from "./lib/summary";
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
  // Summarize errors are reported to the page, which renders them in the
  // page-level alert (same place as the other action errors).
  onError: (message: string | null) => void;
};

export function CalendarWeekTable({
  year,
  calendarWeek,
  onYearChange,
  onCalendarWeekChange,
  onDefaultSelect,
  refreshKey,
  projectIds,
  onError,
}: CalendarWeekProps) {
  const [data, setData] = useState<KWTime[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [targets, setTargets] = useState<WorkingHoursTarget[]>([]);
  const [summarizingWeek, setSummarizingWeek] = useState<{
    year: number;
    week: number;
  } | null>(null);
  const [summary, setSummary] = useState<{
    year: number;
    week: number;
    text: string;
  } | null>(null);
  const [copied, setCopied] = useState(false);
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
      year > 0 ? `/time/calendar_week?year=${year}` : "/time/calendar_week",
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
  }, [year, refreshKey, projectIds]);

  // Ask the backend LLM to summarize all descriptions of that week's time
  // entries. Stop propagation so clicking the button does not also select
  // the week row.
  const handleSummarize = useCallback(
    (event: MouseEvent, row: KWTime) => {
      event.stopPropagation();
      setSummarizingWeek({ year: row.year, week: row.calendar_week });
      onError(null);
      fetchWeekSummary(row.year, row.calendar_week, projectIds)
        .then((json) => {
          setCopied(false);
          setSummary({
            year: row.year,
            week: row.calendar_week,
            text: json.summary,
          });
        })
        .catch((err) =>
          onError(
            err instanceof Error ? err.message : "Failed to summarize week",
          ),
        )
        .finally(() => setSummarizingWeek(null));
    },
    [projectIds, onError],
  );

  // Copies the summary to the clipboard and briefly confirms it.
  const handleCopySummary = async () => {
    if (summary === null) return;
    let ok = false;
    try {
      await navigator.clipboard.writeText(summary.text);
      ok = true;
    } catch {
      // Fallback for non-secure contexts without the Clipboard API.
      const textarea = document.createElement("textarea");
      textarea.value = summary.text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      ok = document.execCommand("copy");
      document.body.removeChild(textarea);
    }
    if (!ok) return;
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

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

    // Per-week LLM summary of the entries' descriptions.
    cols.push({
      id: "summary",
      header: () => "",
      cell: (info) => {
        const row = info.row.original;
        const isSummarizing =
          summarizingWeek !== null &&
          summarizingWeek.year === row.year &&
          summarizingWeek.week === row.calendar_week;
        return (
          <Button
            variant="accent-soft"
            size="sm"
            disabled={summarizingWeek !== null}
            onClick={(event) => handleSummarize(event, row)}
            aria-label={
              isSummarizing
                ? "Summarizing week"
                : `Summarize week ${row.calendar_week} of ${row.year}`
            }
            title={isSummarizing ? "Summarizing week…" : "Summarize week"}
          >
            {isSummarizing ? (
              <Spinner />
            ) : (
              <svg
                aria-hidden
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-4 w-4"
              >
                <path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z" />
                <path d="M20 3v4" />
                <path d="M22 5h-4" />
                <path d="M4 17v2" />
                <path d="M5 18H3" />
              </svg>
            )}
          </Button>
        );
      },
    });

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
  }, [data, targets, projectIds, summarizingWeek, handleSummarize]);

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
    <>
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
      {summary !== null && (
        <Modal
          title={`Week ${summary.week} · ${summary.year}`}
          onClose={() => setSummary(null)}
          wide
        >
          <div className="flex flex-col gap-4">
            <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink-2">
              {summary.text}
            </p>
            <div className="flex justify-end">
              <Button
                variant="accent-soft"
                size="sm"
                onClick={handleCopySummary}
              >
                <svg
                  aria-hidden
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="h-4 w-4"
                >
                  {copied ? (
                    <path d="M20 6 9 17l-5-5" />
                  ) : (
                    <>
                      <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
                      <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
                    </>
                  )}
                </svg>
                {copied ? "Copied!" : "Copy"}
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}

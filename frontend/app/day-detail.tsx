"use client";

import Link from "next/link";
import {
  createColumnHelper,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { apiFetch, withProjectIds } from "./lib/api";
import { ConfirmDialog } from "./components/confirm-dialog";
import { Modal } from "./components/modal";
import { Field, FormFooter } from "./components/form";
import { Button } from "./components/ui/button";
import { Card, CardHeader } from "./components/ui/card";
import { DataTable } from "./components/ui/data-table";
import { Input, Select } from "./components/ui/input";
import { formatHours } from "./lib/format";
import { fetchProjects, type Project } from "./lib/projects";

type TimeEntry = {
  id: number;
  project_id: number;
  start: string;
  end: string;
  description: string | null;
  total_time: number;
};

const columnHelper = createColumnHelper<TimeEntry>();

// "2026-03-04T09:15:00" -> "09:15"
function formatTime(value: string): string {
  return value.slice(11, 16);
}

type DayDetailProps = {
  year: number;
  dayOfYear: number;
  refreshKey: number;
  onEdited: () => void;
  projectIds: number[];
};

export function DayDetail({
  year,
  dayOfYear,
  refreshKey,
  onEdited,
  projectIds,
}: DayDetailProps) {
  const [data, setData] = useState<TimeEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  // No default sorting: the backend already returns the day's entries ordered
  // by start time (earliest first), which is what we want to display.
  const [sorting, setSorting] = useState<SortingState>([]);
  const [debouncedParams, setDebouncedParams] = useState({ year, dayOfYear });
  const [projects, setProjects] = useState<Project[]>([]);
  const [editing, setEditing] = useState<TimeEntry | null>(null);
  const [editProjectId, setEditProjectId] = useState<string>("");
  const [editStart, setEditStart] = useState<string>("");
  const [editEnd, setEditEnd] = useState<string>("");
  const [editDescription, setEditDescription] = useState<string>("");
  const [pendingDelete, setPendingDelete] = useState<TimeEntry | null>(null);
  const debounceTimeout = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (debounceTimeout.current) clearTimeout(debounceTimeout.current);
    debounceTimeout.current = setTimeout(() => {
      setDebouncedParams((prev) =>
        prev.year === year && prev.dayOfYear === dayOfYear
          ? prev
          : { year, dayOfYear },
      );
    }, 500);
    return () => {
      if (debounceTimeout.current) clearTimeout(debounceTimeout.current);
    };
  }, [year, dayOfYear]);

  useEffect(() => {
    fetchProjects()
      .then(setProjects)
      .catch(() => {});
  }, []);

  useEffect(() => {
    setError(null);
    // No day selected yet (the days-of-week table picks one by default).
    if (debouncedParams.dayOfYear <= 0) {
      setData([]);
      return;
    }
    // Year 0 means "all years": the backend rejects year=0 (ge=1), but the
    // endpoint also supports a year-less day lookup.
    apiFetch<TimeEntry[]>(
      withProjectIds(
        `/time/day?${
          debouncedParams.year > 0 ? `year=${debouncedParams.year}&` : ""
        }day_of_year=${debouncedParams.dayOfYear}`,
        projectIds,
      ),
    )
      .then((json) => setData(json))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to fetch data"),
      );
  }, [debouncedParams, refreshKey, projectIds]);

  const openEdit = useCallback((entry: TimeEntry) => {
    setEditing(entry);
    setEditProjectId(String(entry.project_id));
    setEditStart(entry.start.slice(0, 16));
    setEditEnd(entry.end.slice(0, 16));
    setEditDescription(entry.description ?? "");
  }, []);

  const closeEdit = () => {
    setEditing(null);
    setEditProjectId("");
    setEditStart("");
    setEditEnd("");
    setEditDescription("");
  };

  const canSubmitEdit =
    editing !== null &&
    editProjectId !== "" &&
    editStart !== "" &&
    editEnd !== "" &&
    editEnd > editStart;

  const editTimeWorked =
    editStart !== "" && editEnd !== "" && editEnd > editStart
      ? (new Date(editEnd).getTime() - new Date(editStart).getTime()) / 3600000
      : null;

  const handleSubmitEdit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!canSubmitEdit || editing === null) return;
    try {
      await apiFetch(`/time/${editing.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: Number(editProjectId),
          start: editStart,
          end: editEnd,
          description: editDescription === "" ? null : editDescription,
        }),
      });
      closeEdit();
      onEdited();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update time");
    }
  };

  const deleteTime = async (entry: TimeEntry) => {
    try {
      await apiFetch(`/time/?time_id=${entry.id}`, { method: "DELETE" });
      onEdited();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to delete time entry",
      );
    }
  };

  const projectById = useMemo(() => {
    const map = new Map<number, Project>();
    for (const project of projects) map.set(project.id, project);
    return map;
  }, [projects]);

  const columns = useMemo<ColumnDef<TimeEntry, any>[]>(
    () => [
      {
        id: "project",
        accessorFn: (row) => projectById.get(row.project_id)?.name ?? "",
        header: "Project",
        cell: (info) => {
          const project = projectById.get(info.row.original.project_id);
          if (!project) return "—";
          return (
            <Link
              href={`/projects?project=${encodeURIComponent(project.name)}`}
              className="inline-flex items-center gap-1 rounded-md border border-accent-soft-border bg-accent-soft px-2 py-0.5 text-xs font-semibold text-accent-ink transition-colors hover:opacity-80 hover:underline"
            >
              {project.name}
              <svg
                aria-hidden
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-3 w-3"
              >
                <path d="M7 7h10v10" />
                <path d="M7 17 17 7" />
              </svg>
            </Link>
          );
        },
      },
      columnHelper.accessor("start", {
        header: () => "Start",
        cell: (info) => formatTime(info.getValue()),
      }),
      columnHelper.accessor("end", {
        header: () => "End",
        cell: (info) => formatTime(info.getValue()),
      }),
      columnHelper.accessor("total_time", {
        header: () => "Time worked",
        cell: (info) => formatHours(Number(info.getValue())),
      }),
      columnHelper.accessor("description", {
        header: () => "Description",
        cell: (info) => {
          const value = info.getValue();
          return value === null || value === undefined ? (
            "—"
          ) : (
            <span title={value} className="block max-w-xs truncate">
              {value}
            </span>
          );
        },
      }),
      columnHelper.display({
        id: "actions",
        header: () => "",
        cell: (info) => (
          <div className="flex items-center gap-2">
            <Button
              variant="accent-link"
              size="sm"
              type="button"
              onClick={() => openEdit(info.row.original)}
              aria-label="Edit time entry"
            >
              Edit
            </Button>
            <Button
              variant="danger-link"
              size="sm"
              type="button"
              onClick={() => setPendingDelete(info.row.original)}
              aria-label="Delete time entry"
            >
              ×
            </Button>
          </div>
        ),
      }),
    ],
    [openEdit, projectById],
  );

  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <div className="w-full">
      <Card>
        <CardHeader title="Day detail" />
        <DataTable table={table} error={error} emptyMessage="No data found." />
      </Card>
      {editing !== null && (
        <Modal title="Edit time" onClose={closeEdit}>
          <form onSubmit={handleSubmitEdit} className="flex flex-col gap-4">
            <Field id="edit-project-input" label="Project">
              <Select
                id="edit-project-input"
                value={editProjectId}
                onChange={(e) => setEditProjectId(e.target.value)}
              >
                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                    {project.project_nr !== null
                      ? ` (${project.project_nr})`
                      : ""}
                  </option>
                ))}
              </Select>
            </Field>
            <Field id="edit-start-input" label="Start">
              <Input
                id="edit-start-input"
                type="datetime-local"
                value={editStart}
                onChange={(e) => setEditStart(e.target.value)}
              />
            </Field>
            <Field
              id="edit-end-input"
              label="End"
              hint={
                editTimeWorked !== null
                  ? `Time worked: ${editTimeWorked.toFixed(2)} h`
                  : undefined
              }
            >
              <Input
                id="edit-end-input"
                type="datetime-local"
                value={editEnd}
                onChange={(e) => setEditEnd(e.target.value)}
              />
            </Field>
            <Field id="edit-description-input" label="Description">
              <Input
                id="edit-description-input"
                type="text"
                placeholder="(optional)"
                value={editDescription}
                onChange={(e) => setEditDescription(e.target.value)}
              />
            </Field>
            <FormFooter
              onCancel={closeEdit}
              submitLabel="Save"
              submitDisabled={!canSubmitEdit}
            />
          </form>
        </Modal>
      )}
      {pendingDelete !== null && (
        <ConfirmDialog
          title="Delete time entry"
          message={`Delete the ${formatHours(pendingDelete.total_time)}h time entry for ${
            projectById.get(pendingDelete.project_id)?.name ?? "unknown project"
          } (${formatTime(pendingDelete.start)}–${formatTime(
            pendingDelete.end,
          )})?`}
          onConfirm={() => {
            const entry = pendingDelete;
            setPendingDelete(null);
            void deleteTime(entry);
          }}
          onCancel={() => setPendingDelete(null)}
        />
      )}
    </div>
  );
}

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "https://localhost/api";

// Appends the repeated `project_ids` params the /time endpoints accept for
// project filtering; unchanged when no project is selected ("all projects").
export function withProjectIds(url: string, projectIds: number[]): string {
  if (projectIds.length === 0) return url;
  const params = new URLSearchParams();
  for (const id of projectIds) params.append("project_ids", String(id));
  return `${url}${url.includes("?") ? "&" : "?"}${params.toString()}`;
}

/**
 * Fetch a JSON resource from the TimeTracker backend.
 *
 * `path` is relative to API_BASE, e.g. `apiFetch("/time/project")`.
 *
 * Resolves with the parsed JSON body (or `null` for an empty body). Throws
 * an Error when:
 *  - the HTTP status is not 2xx, or
 *  - the backend returns HTTP 200 but the body is `{ "error": ... }`
 *    (the backend uses that convention for some operations instead of
 *    returning a proper error status code).
 *
 * Failed-request messages are best-effort: the backend's `error` field, a
 * FastAPI `detail` (e.g. 422 validation errors), or the raw body text
 * (uvicorn error responses are plain text, not JSON).
 */
export async function apiFetch<T = unknown>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  const text = await res.text();

  // Not every response body is JSON (e.g. uvicorn 500s are plain text), so
  // parsing must not throw on its own.
  let body: unknown = null;
  try {
    body = text === "" ? null : JSON.parse(text);
  } catch {
    body = null;
  }

  if (!res.ok) {
    throw new Error(describeError(body, text, res.status));
  }

  const errorMessage =
    typeof body === "object" && body !== null
      ? (body as { error?: unknown }).error
      : undefined;

  if (typeof errorMessage === "string" && errorMessage) {
    throw new Error(errorMessage);
  }

  return body as T;
}

/**
 * Best-effort message for a failed response: the backend's `error` field,
 * a FastAPI `detail` (a string, or the first message of a validation-error
 * list), or the raw body text.
 */
function describeError(body: unknown, text: string, status: number): string {
  if (typeof body === "object" && body !== null) {
    const obj = body as Record<string, unknown>;
    if (typeof obj.error === "string" && obj.error !== "") return obj.error;
    if (typeof obj.detail === "string" && obj.detail !== "") return obj.detail;
    if (Array.isArray(obj.detail) && obj.detail.length > 0) {
      const first = obj.detail[0] as { msg?: string } | null;
      if (first && typeof first.msg === "string" && first.msg !== "") {
        return first.msg;
      }
    }
  }
  const trimmed = text.trim();
  return trimmed !== "" ? trimmed : `Request failed with status ${status}`;
}

import type { AnalysisViewId } from "../types/api";

const JOB_ID_PATTERN = /^[a-f0-9]{32}$/;
const JOB_QUERY_KEY = "job";
const VIEW_QUERY_KEY = "view";
const ANALYSIS_VIEWS = new Set<AnalysisViewId>([
  "overview",
  "trends",
  "keywords",
  "citations",
  "topics",
  "papers",
]);

export function jobIdFromUrl(value: string): string | null {
  return validJobId(parseUrl(value).searchParams.get(JOB_QUERY_KEY));
}

export function analysisViewFromUrl(value: string): AnalysisViewId {
  const view = parseUrl(value).searchParams.get(VIEW_QUERY_KEY);
  return ANALYSIS_VIEWS.has(view as AnalysisViewId)
    ? (view as AnalysisViewId)
    : "overview";
}

export function resolveInitialJobId(
  currentUrl: string,
  storedJobId: string | null,
): string | null {
  return jobIdFromUrl(currentUrl) ?? validJobId(storedJobId);
}

export function workspaceUrl(
  currentUrl: string,
  jobId: string,
  view: AnalysisViewId,
): string {
  const url = parseUrl(currentUrl);
  url.searchParams.set(JOB_QUERY_KEY, jobId);
  url.searchParams.set(VIEW_QUERY_KEY, view);
  return url.toString();
}

export function syncWorkspaceUrl(
  jobId: string | null,
  view: AnalysisViewId,
): void {
  if (typeof window === "undefined") {
    return;
  }
  const next = jobId
    ? workspaceUrl(window.location.href, jobId, view)
    : withoutWorkspaceState(window.location.href);
  window.history.replaceState(null, "", next);
}

function withoutWorkspaceState(currentUrl: string): string {
  const url = parseUrl(currentUrl);
  url.searchParams.delete(JOB_QUERY_KEY);
  url.searchParams.delete(VIEW_QUERY_KEY);
  return url.toString();
}

function parseUrl(value: string): URL {
  return new URL(value, "http://localhost");
}

function validJobId(value: string | null): string | null {
  const normalized = value?.trim().toLowerCase() ?? "";
  return JOB_ID_PATTERN.test(normalized) ? normalized : null;
}

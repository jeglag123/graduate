import {
  isAnalysisViewId,
  type AnalysisViewId,
} from "./analysisViewIds";

const JOB_ID_PATTERN = /^[a-f0-9]{32}$/;
const JOB_QUERY_KEY = "job";
const VIEW_QUERY_KEY = "view";
const DIRECTION_QUERY_KEY = "direction";

export function jobIdFromUrl(value: string): string | null {
  return validJobId(parseUrl(value).searchParams.get(JOB_QUERY_KEY));
}

export function analysisViewFromUrl(value: string): AnalysisViewId {
  const view = parseUrl(value).searchParams.get(VIEW_QUERY_KEY);
  return isAnalysisViewId(view) ? view : "overview";
}

export function directionIdFromUrl(value: string): string | null {
  const directionId = parseUrl(value).searchParams
    .get(DIRECTION_QUERY_KEY)
    ?.trim();
  return directionId && directionId.length <= 240
    ? directionId
    : null;
}

export function directionIdForJobFromUrl(
  value: string,
  jobId: string,
): string | null {
  return jobIdFromUrl(value) === jobId
    ? directionIdFromUrl(value)
    : null;
}

export function setDirectionScopeInUrl(
  currentUrl: string,
  directionId: string,
): string {
  const url = parseUrl(currentUrl);
  const normalized = directionId.trim();
  if (normalized) {
    url.searchParams.set(DIRECTION_QUERY_KEY, normalized);
  } else {
    url.searchParams.delete(DIRECTION_QUERY_KEY);
  }
  return url.toString();
}

export function clearDirectionScopeInUrl(
  currentUrl: string,
): string {
  return setDirectionScopeInUrl(currentUrl, "");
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
  if (jobIdFromUrl(currentUrl) !== jobId) {
    url.searchParams.delete(DIRECTION_QUERY_KEY);
  }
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

export function shouldPreserveRestoredWorkspaceUrl(
  currentUrl: string,
  recoveryJobId: string | null,
): boolean {
  return Boolean(
    recoveryJobId &&
      jobIdFromUrl(currentUrl) === recoveryJobId,
  );
}

function withoutWorkspaceState(currentUrl: string): string {
  const url = parseUrl(currentUrl);
  url.searchParams.delete(JOB_QUERY_KEY);
  url.searchParams.delete(VIEW_QUERY_KEY);
  url.searchParams.delete(DIRECTION_QUERY_KEY);
  return url.toString();
}

function parseUrl(value: string): URL {
  return new URL(value, "http://localhost");
}

function validJobId(value: string | null): string | null {
  const normalized = value?.trim().toLowerCase() ?? "";
  return JOB_ID_PATTERN.test(normalized) ? normalized : null;
}

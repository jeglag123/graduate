import {
  SOURCE_IDS,
  type RecentSearch,
  type SearchDraft,
  type SourceId,
} from "../types/api";

const STORAGE_KEY = "wenmai.recent-searches.v1";
const MAX_RECENT_SEARCHES = 6;

export function loadRecentSearches(): RecentSearch[] {
  if (typeof window === "undefined") {
    return [];
  }
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed
      .map(readRecentSearch)
      .filter((entry): entry is RecentSearch => entry !== null)
      .slice(0, MAX_RECENT_SEARCHES);
  } catch {
    return [];
  }
}

export function rememberSearch(
  draft: SearchDraft,
  jobId: string,
): RecentSearch[] {
  const entry: RecentSearch = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    topic: draft.topic.trim(),
    startYear: Number(draft.startYear),
    endYear: Number(draft.endYear),
    sources: [...draft.sources],
    limitPerSource: Number(draft.limitPerSource),
    createdAt: new Date().toISOString(),
    jobId,
  };
  const existing = loadRecentSearches();
  const next = [entry, ...existing.filter((item) => !sameQuery(item, entry))]
    .slice(0, MAX_RECENT_SEARCHES);
  persistRecentSearches(next);
  return next;
}

function sameQuery(left: RecentSearch, right: RecentSearch): boolean {
  return (
    left.topic === right.topic &&
    left.startYear === right.startYear &&
    left.endYear === right.endYear &&
    left.limitPerSource === right.limitPerSource &&
    left.sources.length === right.sources.length &&
    left.sources.every((source) => right.sources.includes(source))
  );
}

export function clearRecentSearches(): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Storage can be unavailable in private or restricted browser contexts.
  }
}

export function recentSearchToDraft(entry: RecentSearch): SearchDraft {
  return {
    topic: entry.topic,
    startYear: String(entry.startYear),
    endYear: String(entry.endYear),
    sources: [...entry.sources],
    limitPerSource: String(entry.limitPerSource),
  };
}

function persistRecentSearches(entries: RecentSearch[]): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    // The workspace still works when storage is blocked by the browser.
  }
}

function readRecentSearch(value: unknown): RecentSearch | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const candidate = value as Record<string, unknown>;
  const topic = typeof candidate.topic === "string" ? candidate.topic.trim() : "";
  const startYear = Number(candidate.startYear);
  const endYear = Number(candidate.endYear);
  const limitPerSource = Number(candidate.limitPerSource);
  const createdAt =
    typeof candidate.createdAt === "string"
      ? candidate.createdAt
      : new Date().toISOString();
  const sources = Array.isArray(candidate.sources)
    ? candidate.sources.filter(isSourceId)
    : [];

  if (
    !topic ||
    !Number.isInteger(startYear) ||
    !Number.isInteger(endYear) ||
    !Number.isInteger(limitPerSource) ||
    sources.length === 0
  ) {
    return null;
  }

  return {
    id:
      typeof candidate.id === "string"
        ? candidate.id
        : `${createdAt}-${topic}`,
    topic,
    startYear,
    endYear,
    sources,
    limitPerSource,
    createdAt,
    jobId:
      typeof candidate.jobId === "string" ? candidate.jobId : undefined,
  };
}

function isSourceId(value: unknown): value is SourceId {
  return (
    typeof value === "string" &&
    SOURCE_IDS.includes(value as SourceId)
  );
}

import type {
  DirectionRecommendation,
  DirectionType,
  Paper,
} from "../types/api";

const STORAGE_KEY = "wenmai.direction-todos.v1";
const JOB_ID_PATTERN = /^[a-f0-9]{32}$/;
const DIRECTION_TYPES = new Set<DirectionType>([
  "emerging",
  "bridging",
  "foundational",
]);

export interface DirectionTodoQuery {
  topic: string;
  startYear: number;
  endYear: number;
}

export interface DirectionTodoRepresentativePaper {
  paperId: string;
  title: string;
  doi: string | null;
  year: number | null;
  source: string[];
}

export interface DirectionTodo {
  id: string;
  jobId: string;
  directionId: string;
  title: string;
  directionType: DirectionType;
  keywords: string[];
  representativePapers: DirectionTodoRepresentativePaper[];
  paperIds: string[];
  addedAt: string;
  query: DirectionTodoQuery;
}

export function buildDirectionTodo({
  jobId,
  query,
  direction,
  paperIndex,
}: {
  jobId: string;
  query: {
    topic: string;
    start_year: number;
    end_year: number;
  };
  direction: DirectionRecommendation;
  paperIndex: Map<string, Paper>;
}): DirectionTodo {
  const representativePapers = direction.representative_paper_ids.map(
    (paperId) => representativePaper(paperId, paperIndex.get(paperId)),
  );
  const paperIds = [
    ...direction.representative_paper_ids,
    ...direction.related_papers.map((paper) => paper.paper_id),
  ];
  return {
    id: directionTodoKey(jobId, direction.direction_id),
    jobId,
    directionId: direction.direction_id,
    title: direction.title,
    directionType: direction.direction_type,
    keywords: uniqueStrings(direction.keywords),
    representativePapers,
    paperIds: uniqueStrings(paperIds).sort(compareText),
    addedAt: new Date().toISOString(),
    query: {
      topic: query.topic.trim(),
      startYear: query.start_year,
      endYear: query.end_year,
    },
  };
}

export function directionTodoKey(
  jobId: string,
  directionId: string,
): string {
  return `${jobId.trim().toLowerCase()}:${directionId.trim()}`;
}

export function upsertDirectionTodo(
  todos: readonly DirectionTodo[],
  todo: DirectionTodo,
): DirectionTodo[] {
  const exists = todos.some(
    (item) =>
      item.id === todo.id ||
      (item.jobId === todo.jobId &&
        item.directionId === todo.directionId),
  );
  if (exists) {
    return [...todos];
  }
  return [todo, ...todos].sort(compareTodos);
}

export function removeDirectionTodo(
  todos: readonly DirectionTodo[],
  id: string,
): DirectionTodo[] {
  return todos.filter((todo) => todo.id !== id);
}

export function loadDirectionTodos(): DirectionTodo[] {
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
      .map(readDirectionTodo)
      .filter((todo): todo is DirectionTodo => todo !== null)
      .reduce<DirectionTodo[]>(
        (items, todo) => upsertDirectionTodo(items, todo),
        [],
      )
      .sort(compareTodos);
  } catch {
    return [];
  }
}

export function saveDirectionTodos(todos: readonly DirectionTodo[]): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const unique = todos
      .map(normalizeDirectionTodo)
      .reduce<DirectionTodo[]>(
        (items, todo) => upsertDirectionTodo(items, todo),
        [],
      )
      .sort(compareTodos);
    window.localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify(unique),
    );
  } catch {
    // Persistence is optional when browser storage is restricted.
  }
}

export function clearDirectionTodos(): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Persistence is optional when browser storage is restricted.
  }
}

function readDirectionTodo(value: unknown): DirectionTodo | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const candidate = value as Record<string, unknown>;
  const jobId =
    typeof candidate.jobId === "string"
      ? candidate.jobId.trim().toLowerCase()
      : "";
  const directionId =
    typeof candidate.directionId === "string"
      ? candidate.directionId.trim()
      : "";
  const title =
    typeof candidate.title === "string" ? candidate.title.trim() : "";
  const directionType =
    typeof candidate.directionType === "string" &&
    DIRECTION_TYPES.has(candidate.directionType as DirectionType)
      ? (candidate.directionType as DirectionType)
      : null;
  const keywords = stringArray(candidate.keywords);
  const paperIds = stringArray(candidate.paperIds);
  const representativePapers = Array.isArray(
    candidate.representativePapers,
  )
    ? candidate.representativePapers
        .map(readRepresentativePaper)
        .filter(
          (
            paper,
          ): paper is DirectionTodoRepresentativePaper =>
            paper !== null,
        )
    : [];
  const query = readQuery(candidate.query);
  const addedAt =
    typeof candidate.addedAt === "string" &&
    !Number.isNaN(Date.parse(candidate.addedAt))
      ? new Date(candidate.addedAt).toISOString()
      : "";

  if (
    !JOB_ID_PATTERN.test(jobId) ||
    !directionId ||
    !title ||
    !directionType ||
    !query ||
    !addedAt
  ) {
    return null;
  }

  return {
    id: directionTodoKey(jobId, directionId),
    jobId,
    directionId,
    title,
    directionType,
    keywords,
    representativePapers,
    paperIds,
    addedAt,
    query,
  };
}

function readRepresentativePaper(
  value: unknown,
): DirectionTodoRepresentativePaper | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const candidate = value as Record<string, unknown>;
  const paperId =
    typeof candidate.paperId === "string"
      ? candidate.paperId.trim()
      : "";
  if (!paperId) {
    return null;
  }
  return {
    paperId,
    title:
      typeof candidate.title === "string" && candidate.title.trim()
        ? candidate.title.trim()
        : paperId,
    doi:
      typeof candidate.doi === "string" && candidate.doi.trim()
        ? candidate.doi.trim()
        : null,
    year:
      typeof candidate.year === "number" &&
      Number.isInteger(candidate.year)
        ? candidate.year
        : null,
    source: stringArray(candidate.source),
  };
}

function readQuery(value: unknown): DirectionTodoQuery | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const candidate = value as Record<string, unknown>;
  const topic =
    typeof candidate.topic === "string" ? candidate.topic.trim() : "";
  const startYear = Number(candidate.startYear);
  const endYear = Number(candidate.endYear);
  if (
    !topic ||
    !Number.isInteger(startYear) ||
    !Number.isInteger(endYear)
  ) {
    return null;
  }
  return { topic, startYear, endYear };
}

function representativePaper(
  paperId: string,
  paper: Paper | undefined,
): DirectionTodoRepresentativePaper {
  return {
    paperId,
    title: paper?.title.trim() || paperId,
    doi: paper?.doi ?? null,
    year: paper?.year ?? null,
    source: uniqueStrings(paper?.source ?? []),
  };
}

function normalizeDirectionTodo(todo: DirectionTodo): DirectionTodo {
  return {
    ...todo,
    keywords: uniqueStrings(todo.keywords),
    paperIds: uniqueStrings(todo.paperIds).sort(compareText),
  };
}

function stringArray(value: unknown): string[] {
  return Array.isArray(value)
    ? uniqueStrings(
        value.filter(
          (item): item is string =>
            typeof item === "string" && Boolean(item.trim()),
        ),
      )
    : [];
}

function uniqueStrings(values: readonly string[]): string[] {
  return [...new Set(values.map((value) => value.trim()).filter(Boolean))];
}

function compareTodos(left: DirectionTodo, right: DirectionTodo): number {
  return (
    right.addedAt.localeCompare(left.addedAt) ||
    compareText(left.id, right.id)
  );
}

function compareText(left: string, right: string): number {
  return left.localeCompare(right);
}

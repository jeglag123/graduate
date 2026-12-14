import type {
  DirectionRecommendation,
  DirectionType,
  Paper,
} from "../types/api";

export const DIRECTION_TODO_STORAGE_KEY =
  "wenmai.direction-todos.v2";
export const DIRECTION_TODO_LEGACY_STORAGE_KEY =
  "wenmai.direction-todos.v1";
export const DIRECTION_TODO_STORAGE_VERSION = 2;
export const DIRECTION_TODO_UNDO_WINDOW_MS = 5_000;

const JOB_ID_PATTERN = /^[a-f0-9]{32}$/;
const DIRECTION_TYPES = new Set<DirectionType>([
  "emerging",
  "bridging",
  "foundational",
]);
const DIRECTION_STATUSES = new Set<DirectionTodoStatus>([
  "unread",
  "reading",
  "completed",
]);
const STATUS_ORDER: Record<DirectionTodoStatus, number> = {
  unread: 0,
  reading: 1,
  completed: 2,
};

export type DirectionTodoStatus =
  | "unread"
  | "reading"
  | "completed";
export type DirectionTodoSort = "added" | "status";
export type DirectionTodoStorageNoticeCode =
  | "migrated"
  | "invalid_data";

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
  status: DirectionTodoStatus;
  query: DirectionTodoQuery;
}

export interface DirectionTodoStorageNotice {
  code: DirectionTodoStorageNoticeCode;
  message: string;
}

export interface DirectionTodoLoadResult {
  todos: DirectionTodo[];
  notice: DirectionTodoStorageNotice | null;
}

export interface DirectionTodoUndo {
  todo: DirectionTodo;
  startedAt: number;
}

export const DIRECTION_TODO_STATUS_LABELS: Record<
  DirectionTodoStatus,
  string
> = {
  unread: "待读",
  reading: "在读",
  completed: "已完成",
};
const DIRECTION_TYPE_LABELS: Record<DirectionType, string> = {
  emerging: "新兴方向",
  bridging: "交叉方向",
  foundational: "基础方向",
};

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
    status: "unread",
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
  return [todo, ...todos].sort(compareAddedTodos);
}

export function setDirectionTodoStatus(
  todos: readonly DirectionTodo[],
  id: string,
  status: DirectionTodoStatus,
): DirectionTodo[] {
  return todos.map((todo) =>
    todo.id === id ? { ...todo, status } : todo,
  );
}

export function removeDirectionTodo(
  todos: readonly DirectionTodo[],
  id: string,
): DirectionTodo[] {
  return todos.filter((todo) => todo.id !== id);
}

export function restoreDirectionTodo(
  todos: readonly DirectionTodo[],
  todo: DirectionTodo,
): DirectionTodo[] {
  return upsertDirectionTodo(todos, todo);
}

export function createDirectionTodoUndo(
  todo: DirectionTodo,
  startedAt = Date.now(),
): DirectionTodoUndo {
  return { todo, startedAt };
}

export function canUndoDirectionTodo(
  undo: DirectionTodoUndo,
  now = Date.now(),
): boolean {
  const elapsed = now - undo.startedAt;
  return elapsed >= 0 && elapsed < DIRECTION_TODO_UNDO_WINDOW_MS;
}

export function filterDirectionTodos(
  todos: readonly DirectionTodo[],
  query: string,
): DirectionTodo[] {
  const normalized = normalizeSearchText(query);
  if (!normalized) {
    return [...todos];
  }
  return todos.filter((todo) =>
    [
      todo.title,
      todo.directionId,
      todo.query.topic,
      DIRECTION_TODO_STATUS_LABELS[todo.status],
      ...todo.keywords,
      ...todo.representativePapers.map((paper) => paper.title),
    ].some((value) => normalizeSearchText(value).includes(normalized)),
  );
}

export function sortDirectionTodos(
  todos: readonly DirectionTodo[],
  sort: DirectionTodoSort,
): DirectionTodo[] {
  return [...todos].sort(
    sort === "status" ? compareByStatus : compareAddedTodos,
  );
}

export function loadDirectionTodos(): DirectionTodo[] {
  return loadDirectionTodosState().todos;
}

export function loadDirectionTodosState(): DirectionTodoLoadResult {
  if (typeof window === "undefined") {
    return emptyLoadResult();
  }
  try {
    const current = window.localStorage.getItem(
      DIRECTION_TODO_STORAGE_KEY,
    );
    if (current !== null) {
      return readCurrentState(current);
    }
    const legacy = window.localStorage.getItem(
      DIRECTION_TODO_LEGACY_STORAGE_KEY,
    );
    if (legacy === null) {
      return emptyLoadResult();
    }
    return migrateLegacyState(legacy);
  } catch {
    return invalidDataResult();
  }
}

export function saveDirectionTodos(todos: readonly DirectionTodo[]): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const unique = normalizeTodos(todos);
    window.localStorage.setItem(
      DIRECTION_TODO_STORAGE_KEY,
      JSON.stringify({
        version: DIRECTION_TODO_STORAGE_VERSION,
        todos: unique,
      }),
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
    window.localStorage.removeItem(DIRECTION_TODO_STORAGE_KEY);
    window.localStorage.removeItem(
      DIRECTION_TODO_LEGACY_STORAGE_KEY,
    );
  } catch {
    // Persistence is optional when browser storage is restricted.
  }
}

export function directionTodosToMarkdown(
  todos: readonly DirectionTodo[],
  generatedAt = new Date().toISOString(),
): string {
  const lines = [
    "# 方向待办",
    "",
    `生成时间：${formatMarkdownDate(generatedAt)}`,
    `事项数量：${todos.length}`,
    "",
  ];
  if (todos.length === 0) {
    lines.push("当前没有待办事项。");
    return `${lines.join("\n")}\n`;
  }
  todos.forEach((todo, index) => {
    lines.push(
      `## ${index + 1}. ${markdownText(todo.title)}`,
      "",
      `- 状态：${DIRECTION_TODO_STATUS_LABELS[todo.status]}`,
      `- 方向类型：${DIRECTION_TYPE_LABELS[todo.directionType]}`,
      `- 来源查询：${markdownText(todo.query.topic)} · ` +
        `${todo.query.startYear}–${todo.query.endYear}`,
      `- 加入时间：${formatMarkdownDate(todo.addedAt)}`,
      `- 关键词：${todo.keywords.length > 0 ? todo.keywords.map(markdownText).join("、") : "无"}`,
      "",
      "### 代表论文",
      "",
    );
    if (todo.representativePapers.length === 0) {
      lines.push("当前结果没有返回代表论文标题。");
    } else {
      todo.representativePapers.forEach((paper) => {
        const doi = paper.doi
          ? `，DOI: ${markdownText(paper.doi)}`
          : "";
        lines.push(
          `- ${markdownText(paper.title)}（${paper.year ?? "年份未知"}${doi}）`,
        );
      });
    }
    lines.push("");
  });
  return `${lines.join("\n").trimEnd()}\n`;
}

function readCurrentState(raw: string): DirectionTodoLoadResult {
  const parsed = parseJson(raw);
  if (
    !isRecord(parsed) ||
    parsed.version !== DIRECTION_TODO_STORAGE_VERSION ||
    !Array.isArray(parsed.todos)
  ) {
    return invalidDataResult();
  }
  const todos = parsed.todos.map((value) =>
    readDirectionTodo(value, true),
  );
  if (todos.some((todo) => todo === null)) {
    return invalidDataResult();
  }
  return {
    todos: normalizeTodos(todos as DirectionTodo[]),
    notice: null,
  };
}

function migrateLegacyState(raw: string): DirectionTodoLoadResult {
  const parsed = parseJson(raw);
  if (!Array.isArray(parsed)) {
    return invalidDataResult();
  }
  const todos = parsed.map((value) =>
    readDirectionTodo(value, false),
  );
  if (todos.some((todo) => todo === null)) {
    return invalidDataResult();
  }
  const normalized = normalizeTodos(todos as DirectionTodo[]);
  try {
    window.localStorage.setItem(
      DIRECTION_TODO_STORAGE_KEY,
      JSON.stringify({
        version: DIRECTION_TODO_STORAGE_VERSION,
        todos: normalized,
      }),
    );
    window.localStorage.removeItem(
      DIRECTION_TODO_LEGACY_STORAGE_KEY,
    );
  } catch {
    // Keep the legacy payload if the browser refuses the migration write.
  }
  return {
    todos: normalized,
    notice: {
      code: "migrated",
      message:
        "方向待办已自动升级到新版格式，原有事项均已保留。",
    },
  };
}

function readDirectionTodo(
  value: unknown,
  requireStatus: boolean,
): DirectionTodo | null {
  if (!isRecord(value)) {
    return null;
  }
  const candidate = value;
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
  if (requireStatus && !hasValidCurrentCollections(candidate)) {
    return null;
  }
  const status = readStatus(candidate.status);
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
    (requireStatus && !status) ||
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
    status: status ?? "unread",
    query,
  };
}

function readRepresentativePaper(
  value: unknown,
): DirectionTodoRepresentativePaper | null {
  if (!isRecord(value)) {
    return null;
  }
  const candidate = value;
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
  if (!isRecord(value)) {
    return null;
  }
  const candidate = value;
  const topic =
    typeof candidate.topic === "string" ? candidate.topic.trim() : "";
  const startYear = Number(candidate.startYear);
  const endYear = Number(candidate.endYear);
  if (
    !topic ||
    !Number.isInteger(startYear) ||
    !Number.isInteger(endYear) ||
    startYear > endYear
  ) {
    return null;
  }
  return { topic, startYear, endYear };
}

function readStatus(value: unknown): DirectionTodoStatus | null {
  return typeof value === "string" &&
    DIRECTION_STATUSES.has(value as DirectionTodoStatus)
    ? (value as DirectionTodoStatus)
    : null;
}

function hasValidCurrentCollections(
  candidate: Record<string, unknown>,
): boolean {
  return (
    isStringArray(candidate.keywords) &&
    isStringArray(candidate.paperIds) &&
    Array.isArray(candidate.representativePapers) &&
    candidate.representativePapers.every((paper) =>
      hasValidRepresentativePaper(paper),
    )
  );
}

function hasValidRepresentativePaper(value: unknown): boolean {
  if (!isRecord(value)) {
    return false;
  }
  return (
    typeof value.paperId === "string" &&
    Boolean(value.paperId.trim()) &&
    typeof value.title === "string" &&
    (typeof value.doi === "string" || value.doi === null) &&
    (value.year === null ||
      (typeof value.year === "number" &&
        Number.isInteger(value.year))) &&
    isStringArray(value.source)
  );
}

function isStringArray(value: unknown): value is string[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item) => typeof item === "string" && Boolean(item.trim()),
    )
  );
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

function normalizeTodos(
  todos: readonly DirectionTodo[],
): DirectionTodo[] {
  return todos
    .map(normalizeDirectionTodo)
    .reduce<DirectionTodo[]>(
      (items, todo) => upsertDirectionTodo(items, todo),
      [],
    )
    .sort(compareAddedTodos);
}

function normalizeDirectionTodo(todo: DirectionTodo): DirectionTodo {
  return {
    ...todo,
    keywords: uniqueStrings(todo.keywords),
    paperIds: uniqueStrings(todo.paperIds).sort(compareText),
    representativePapers: todo.representativePapers.map((paper) => ({
      ...paper,
      source: uniqueStrings(paper.source),
    })),
    status: DIRECTION_STATUSES.has(todo.status)
      ? todo.status
      : "unread",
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

function compareAddedTodos(
  left: DirectionTodo,
  right: DirectionTodo,
): number {
  return (
    right.addedAt.localeCompare(left.addedAt) ||
    compareText(left.id, right.id)
  );
}

function compareByStatus(
  left: DirectionTodo,
  right: DirectionTodo,
): number {
  return (
    STATUS_ORDER[left.status] - STATUS_ORDER[right.status] ||
    compareAddedTodos(left, right)
  );
}

function compareText(left: string, right: string): number {
  return left.localeCompare(right);
}

function normalizeSearchText(value: string): string {
  return value.trim().toLocaleLowerCase("zh-CN");
}

function markdownText(value: string): string {
  return value.replace(/([\\`*_\[\]<>#])/g, "\\$1");
}

function formatMarkdownDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function parseJson(raw: string): unknown {
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function emptyLoadResult(): DirectionTodoLoadResult {
  return { todos: [], notice: null };
}

function invalidDataResult(): DirectionTodoLoadResult {
  return {
    todos: [],
    notice: {
      code: "invalid_data",
      message:
        "方向待办数据损坏或格式不受支持，已安全回退为空列表。你仍可重新加入待办。",
    },
  };
}

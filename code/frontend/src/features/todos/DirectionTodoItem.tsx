import { useRef, useState, type KeyboardEvent } from "react";
import {
  ArrowRight,
  BookmarkX,
  Copy,
  ExternalLink,
  RotateCcw,
  Trash2,
} from "lucide-react";

import { directionAnchorId } from "../../lib/directionScope";
import {
  DIRECTION_TODO_STATUS_LABELS,
  type DirectionTodo,
  type DirectionTodoStatus,
} from "../../lib/directionTodos";
import {
  type DirectionTodoAvailability,
} from "../../lib/directionTodoAvailability";
import { doiUrl } from "../../lib/paperMetadata";
import { DirectionTodoAvailabilityNotice } from "./DirectionTodoAvailabilityNotice";

const DIRECTION_TYPE_LABELS: Record<
  DirectionTodo["directionType"],
  string
> = {
  emerging: "新兴方向",
  bridging: "交叉方向",
  foundational: "基础方向",
};

interface DirectionTodoItemProps {
  todo: DirectionTodo;
  availability?: DirectionTodoAvailability;
  currentUrl: string;
  onRemove: (todo: DirectionTodo) => void;
  onStatusChange: (
    id: string,
    status: DirectionTodoStatus,
  ) => void;
  onNavigate: () => void;
  onMoveFocus: (id: string, direction: -1 | 1) => void;
  onRetryAvailability: () => void;
}

export function DirectionTodoItem({
  todo,
  availability,
  currentUrl,
  onRemove,
  onStatusChange,
  onNavigate,
  onMoveFocus,
  onRetryAvailability,
}: DirectionTodoItemProps) {
  const primaryActionRef = useRef<HTMLAnchorElement>(null);
  const copyButtonRef = useRef<HTMLButtonElement>(null);
  const [copyFeedback, setCopyFeedback] = useState<string | null>(null);
  const invalid = availability === "invalid";
  const analysisUrl = todoWorkspaceUrl(
    currentUrl,
    todo.jobId,
    "topics",
    null,
    directionAnchorId(todo.directionId),
  );
  const paperScopeUrl = todoWorkspaceUrl(
    currentUrl,
    todo.jobId,
    "papers",
    todo.directionId,
  );

  function handleItemKeyDown(
    event: KeyboardEvent<HTMLElement>,
  ) {
    if (event.target !== event.currentTarget) {
      return;
    }
    if (
      event.key === "ArrowDown" ||
      event.key === "ArrowRight" ||
      event.key === "ArrowUp" ||
      event.key === "ArrowLeft"
    ) {
      event.preventDefault();
      onMoveFocus(
        todo.id,
        event.key === "ArrowDown" || event.key === "ArrowRight"
          ? 1
          : -1,
      );
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      if (invalid) {
        copyButtonRef.current?.click();
      } else {
        primaryActionRef.current?.click();
      }
    }
  }

  async function copyKeywords() {
    setCopyFeedback(null);
    try {
      await writeClipboard(todo.keywords.join("、"));
      setCopyFeedback("关键词已复制");
    } catch {
      setCopyFeedback("复制失败，请手动选择关键词");
    }
  }

  return (
    <article
      id={todoDomId(todo.id)}
      role="listitem"
      tabIndex={0}
      data-todo-item={todo.id}
      data-todo-status={todo.status}
      aria-label={`待办项：${todo.title}。使用方向键切换，按 Enter 激活。`}
      onKeyDown={handleItemKeyDown}
      className="min-w-0 rounded-[7px] border border-line bg-surface p-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <span className="rounded-[4px] border border-line bg-surface-strong px-1.5 py-0.5 text-[10px] font-medium text-ink-muted">
            {DIRECTION_TYPE_LABELS[todo.directionType]}
          </span>
          <h3 className="mt-2 break-words text-sm font-semibold leading-6 text-ink">
            {todo.title}
          </h3>
        </div>
        <button
          type="button"
          onClick={() => onRemove(todo)}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-[6px] text-ink-faint hover:bg-danger-soft hover:text-danger-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
          aria-label={`移除待办：${todo.title}`}
        >
          <BookmarkX size={16} strokeWidth={1.8} aria-hidden="true" />
        </button>
      </div>

      <DirectionTodoAvailabilityNotice
        availability={availability}
        onRetry={onRetryAvailability}
      />

      <div className="mt-3 flex flex-wrap items-end justify-between gap-3">
        <p className="min-w-0 break-words text-[11px] leading-5 text-ink-muted">
          来源查询：{todo.query.topic} · {todo.query.startYear}–
          {todo.query.endYear}
        </p>
        <label className="shrink-0 text-[10px] font-medium text-ink-faint">
          阅读状态
          <select
            value={todo.status}
            onChange={(event) =>
              onStatusChange(
                todo.id,
                event.target.value as DirectionTodoStatus,
              )
            }
            className="mt-1 block min-h-10 rounded-[5px] border border-line bg-surface px-2 text-xs text-ink focus-visible:border-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/20"
            aria-label={`待办状态：${todo.title}`}
          >
            {Object.entries(DIRECTION_TODO_STATUS_LABELS).map(
              ([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ),
            )}
          </select>
        </label>
      </div>
      <p className="mt-1 text-[10px] leading-4 text-ink-faint">
        加入时间：{formatDate(todo.addedAt)}
      </p>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {todo.keywords.map((keyword) => (
          <span
            key={keyword}
            className="max-w-full break-words rounded-[4px] border border-line bg-surface-strong px-2 py-1 text-[10px] text-ink-muted"
          >
            {keyword}
          </span>
        ))}
      </div>

      <div className="mt-3 border-t border-line pt-3">
        <p className="text-[10px] font-medium text-ink-faint">
          代表论文
        </p>
        {todo.representativePapers.length > 0 ? (
          <ul className="mt-1.5 space-y-1.5">
            {todo.representativePapers.map((paper) => (
              <li key={paper.paperId}>
                {paper.doi && !invalid ? (
                  <a
                    href={doiUrl(paper.doi)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex min-h-10 max-w-full items-center gap-1 break-all text-left text-[11px] leading-4 text-citation-strong underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-citation/35"
                  >
                    {paper.title}
                    <ExternalLink
                      size={11}
                      strokeWidth={1.8}
                      className="shrink-0"
                      aria-hidden="true"
                    />
                  </a>
                ) : (
                  <p className="break-words py-2 text-[11px] leading-4 text-ink-muted">
                    {paper.title}
                  </p>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-[11px] leading-5 text-ink-muted">
            当前结果没有返回代表论文标题。
          </p>
        )}
      </div>

      <div className="mt-3 grid gap-2 border-t border-line pt-3 sm:grid-cols-2">
        <button
          ref={copyButtonRef}
          type="button"
          onClick={() => void copyKeywords()}
          className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2 text-[11px] font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
        >
          <Copy size={13} strokeWidth={1.8} aria-hidden="true" />
          复制关键词
        </button>
        {!invalid ? (
          <>
            <a
              href={analysisUrl}
              onClick={onNavigate}
              className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2 text-[11px] font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
            >
              <RotateCcw
                size={13}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              打开原分析
            </a>
            <a
              ref={primaryActionRef}
              href={paperScopeUrl}
              onClick={onNavigate}
              className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] bg-accent px-2 text-[11px] font-semibold text-white hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2 sm:col-span-2"
            >
              查看论文范围
              <ArrowRight
                size={13}
                strokeWidth={1.9}
                aria-hidden="true"
              />
            </a>
          </>
        ) : null}
      </div>
      <p
        className="mt-1 min-h-4 text-center text-[10px] text-ink-faint"
        aria-live="polite"
      >
        {copyFeedback}
      </p>
      <button
        type="button"
        onClick={() => onRemove(todo)}
        className="inline-flex min-h-10 w-full items-center justify-center gap-1.5 rounded-[6px] px-2 text-[11px] font-medium text-danger-strong hover:bg-danger-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
      >
        <Trash2 size={13} strokeWidth={1.8} aria-hidden="true" />
        移除
      </button>
    </article>
  );
}

function todoWorkspaceUrl(
  currentUrl: string,
  jobId: string,
  view: "topics" | "papers",
  directionId: string | null,
  hash = "",
): string {
  const url = new URL(currentUrl, "http://localhost");
  url.searchParams.set("job", jobId);
  url.searchParams.set("view", view);
  if (directionId) {
    url.searchParams.set("direction", directionId);
  } else {
    url.searchParams.delete("direction");
  }
  url.hash = hash;
  return url.toString();
}

function todoDomId(id: string): string {
  return `direction-todo-${id}`;
}

function formatDate(value: string): string {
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

async function writeClipboard(value: string): Promise<void> {
  if (!value) {
    throw new Error("没有可复制的关键词");
  }
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  textarea.remove();
  if (!copied) {
    throw new Error("浏览器拒绝复制");
  }
}

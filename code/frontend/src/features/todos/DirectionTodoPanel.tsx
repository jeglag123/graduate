import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import {
  ArrowRight,
  BookmarkX,
  ExternalLink,
  ListTodo,
  RotateCcw,
  Trash2,
  X,
} from "lucide-react";

import { directionAnchorId } from "../../lib/directionScope";
import type { DirectionTodo } from "../../lib/directionTodos";
import { doiUrl } from "../../lib/paperMetadata";

interface DirectionTodoPanelProps {
  todos: readonly DirectionTodo[];
  currentUrl?: string;
  onClose: () => void;
  onRemove: (id: string) => void;
  onClear: () => void;
}

const DIRECTION_TYPE_LABELS: Record<
  DirectionTodo["directionType"],
  string
> = {
  emerging: "新兴方向",
  bridging: "交叉方向",
  foundational: "基础方向",
};

export function DirectionTodoPanel({
  todos,
  currentUrl =
    typeof window === "undefined"
      ? "http://localhost/"
      : window.location.href,
  onClose,
  onRemove,
  onClear,
}: DirectionTodoPanelProps) {
  const panelRef = useRef<HTMLElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    const appRoot = document.getElementById("root");
    const previousInert = appRoot?.inert ?? false;
    document.body.style.overflow = "hidden";
    if (appRoot) {
      appRoot.inert = true;
    }
    closeButtonRef.current?.focus();

    function handleKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key === "Tab") {
        trapFocus(event, panelRef.current);
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
      if (appRoot) {
        appRoot.inert = previousInert;
      }
      previous?.focus();
    };
  }, [onClose]);

  const panel = (
    <div className="fixed inset-0 z-50">
      <button
        type="button"
        className="absolute inset-0 bg-ink/30"
        aria-label="关闭方向待办"
        onClick={onClose}
      />
      <aside
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="direction-todo-heading"
        className="absolute inset-x-0 bottom-0 flex max-h-[92dvh] min-h-[55dvh] flex-col overflow-hidden rounded-t-[10px] border border-line bg-surface shadow-[0_18px_60px_rgba(23,34,29,0.22)] sm:inset-y-0 sm:left-auto sm:right-0 sm:max-h-none sm:w-[min(460px,calc(100vw-32px))] sm:rounded-none sm:rounded-l-[10px]"
      >
        <header className="flex items-start justify-between gap-3 border-b border-line px-5 py-4 sm:px-6">
          <div className="flex min-w-0 items-start gap-3">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-[7px] border border-line bg-surface-strong text-ink-muted">
              <ListTodo size={17} strokeWidth={1.8} aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2
                  id="direction-todo-heading"
                  className="text-[17px] font-semibold text-ink"
                >
                  方向待办
                </h2>
                <span className="rounded-[4px] border border-line bg-surface-strong px-1.5 py-0.5 text-[10px] tabular-nums text-ink-muted">
                  {todos.length}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-5 text-ink-muted">
                候选事项只保存在当前浏览器，不依赖账号。
              </p>
            </div>
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            className="grid h-10 w-10 shrink-0 place-items-center rounded-[6px] text-ink-muted hover:bg-surface-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
            aria-label="关闭方向待办"
          >
            <X size={18} strokeWidth={1.8} aria-hidden="true" />
          </button>
        </header>

        {todos.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center px-6 py-12 text-center">
            <BookmarkX
              size={30}
              strokeWidth={1.5}
              className="text-ink-faint"
              aria-hidden="true"
            />
            <p className="mt-4 text-sm font-semibold text-ink">
              还没有候选事项
            </p>
            <p className="mt-1 max-w-[34ch] text-xs leading-5 text-ink-muted">
              在选题页的方向卡片选择“加入待办”，刷新或下次打开仍会保留。
            </p>
          </div>
        ) : (
          <>
            <div className="flex justify-end border-b border-line px-5 py-2 sm:px-6">
              <button
                type="button"
                onClick={onClear}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-[5px] px-2 text-[11px] font-medium text-danger-strong hover:bg-danger-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
              >
                <Trash2 size={13} strokeWidth={1.8} aria-hidden="true" />
                清空待办
              </button>
            </div>
            <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4 sm:px-5">
              {todos.map((todo) => (
                <TodoItem
                  key={todo.id}
                  todo={todo}
                  currentUrl={currentUrl}
                  onRemove={onRemove}
                  onNavigate={onClose}
                />
              ))}
            </div>
          </>
        )}
      </aside>
    </div>
  );
  return typeof document === "undefined"
    ? panel
    : createPortal(panel, document.body);
}

function TodoItem({
  todo,
  currentUrl,
  onRemove,
  onNavigate,
}: {
  todo: DirectionTodo;
  currentUrl: string;
  onRemove: (id: string) => void;
  onNavigate: () => void;
}) {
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
  return (
    <article className="min-w-0 rounded-[7px] border border-line bg-surface p-4">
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
          onClick={() => onRemove(todo.id)}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-[6px] text-ink-faint hover:bg-danger-soft hover:text-danger-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
          aria-label={`移除待办：${todo.title}`}
        >
          <BookmarkX size={16} strokeWidth={1.8} aria-hidden="true" />
        </button>
      </div>

      <p className="mt-2 break-words text-[11px] leading-5 text-ink-muted">
        来源查询：{todo.query.topic} · {todo.query.startYear}–
        {todo.query.endYear}
      </p>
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
                {paper.doi ? (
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
        <a
          href={analysisUrl}
          onClick={onNavigate}
          className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2 text-[11px] font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
        >
          <RotateCcw size={13} strokeWidth={1.8} aria-hidden="true" />
          打开原分析
        </a>
        <a
          href={paperScopeUrl}
          onClick={onNavigate}
          className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] bg-accent px-2 text-[11px] font-semibold text-white hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2"
        >
          查看论文范围
          <ArrowRight size={13} strokeWidth={1.9} aria-hidden="true" />
        </a>
      </div>
      <button
        type="button"
        onClick={() => onRemove(todo.id)}
        className="mt-2 inline-flex min-h-10 w-full items-center justify-center gap-1.5 rounded-[6px] px-2 text-[11px] font-medium text-danger-strong hover:bg-danger-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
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

function trapFocus(
  event: globalThis.KeyboardEvent,
  container: HTMLElement | null,
) {
  if (!container) {
    return;
  }
  const focusable = Array.from(
    container.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  );
  if (focusable.length === 0) {
    return;
  }
  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ListTodo,
  RotateCcw,
  X,
} from "lucide-react";

import {
  DIRECTION_TODO_UNDO_WINDOW_MS,
  canUndoDirectionTodo,
  createDirectionTodoUndo,
  directionTodosToMarkdown,
  filterDirectionTodos,
  sortDirectionTodos,
  type DirectionTodo,
  type DirectionTodoSort,
  type DirectionTodoStatus,
  type DirectionTodoStorageNotice,
  type DirectionTodoUndo,
} from "../../lib/directionTodos";
import type { DirectionTodoAvailability } from "../../lib/directionTodoAvailability";
import { DirectionTodoClearAction } from "./DirectionTodoClearAction";
import { DirectionTodoEmptyState } from "./DirectionTodoEmptyState";
import { DirectionTodoItem } from "./DirectionTodoItem";
import { DirectionTodoToolbar } from "./DirectionTodoToolbar";
import { DirectionTodoUndoBar } from "./DirectionTodoUndoBar";

interface DirectionTodoPanelProps {
  todos: readonly DirectionTodo[];
  currentUrl?: string;
  availabilityByJobId?: Record<string, DirectionTodoAvailability>;
  storageNotice?: DirectionTodoStorageNotice | null;
  onClose: () => void;
  onRemove: (id: string) => void;
  onRestore?: (todo: DirectionTodo) => void;
  onClear: () => void;
  onStatusChange?: (id: string, status: DirectionTodoStatus) => void;
  onGoToDirections?: () => void;
  onRetryAvailability?: () => void;
}

export function DirectionTodoPanel({
  todos,
  currentUrl =
    typeof window === "undefined"
      ? "http://localhost/"
      : window.location.href,
  availabilityByJobId = {},
  storageNotice = null,
  onClose,
  onRemove,
  onRestore = () => {},
  onClear,
  onStatusChange = () => {},
  onGoToDirections = () => {},
  onRetryAvailability = () => {},
}: DirectionTodoPanelProps) {
  const panelRef = useRef<HTMLElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<DirectionTodoSort>("added");
  const [undo, setUndo] = useState<DirectionTodoUndo | null>(null);
  const visibleTodos = useMemo(
    () => sortDirectionTodos(filterDirectionTodos(todos, query), sort),
    [query, sort, todos],
  );

  useEffect(() => {
    const activeElement =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const previous =
      activeElement && activeElement !== document.body
        ? activeElement
        : null;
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
      restoreTodoTrigger(previous);
    };
  }, [onClose]);

  useEffect(() => {
    if (!undo) {
      return;
    }
    const elapsed = Date.now() - undo.startedAt;
    const remaining = Math.max(
      0,
      DIRECTION_TODO_UNDO_WINDOW_MS - elapsed,
    );
    const timer = window.setTimeout(() => setUndo(null), remaining);
    return () => window.clearTimeout(timer);
  }, [undo]);

  function removeTodo(todo: DirectionTodo) {
    onRemove(todo.id);
    setUndo(createDirectionTodoUndo(todo));
  }

  function restoreRemovedTodo() {
    if (!undo || !canUndoDirectionTodo(undo)) {
      setUndo(null);
      return;
    }
    onRestore(undo.todo);
    setUndo(null);
  }

  function focusAdjacentTodo(id: string, direction: -1 | 1) {
    const items = Array.from(
      panelRef.current?.querySelectorAll<HTMLElement>(
        "[data-todo-item]",
      ) ?? [],
    );
    if (items.length === 0) {
      return;
    }
    const currentIndex = items.findIndex(
      (item) => item.dataset.todoItem === id,
    );
    const nextIndex =
      (Math.max(0, currentIndex) + direction + items.length) %
      items.length;
    items[nextIndex]?.focus();
  }

  function exportMarkdown() {
    const markdown = directionTodosToMarkdown(visibleTodos);
    const blob = new Blob([markdown], {
      type: "text/markdown;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `direction-todos-${new Date()
      .toISOString()
      .slice(0, 10)}.md`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 0);
  }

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
        className="absolute inset-x-0 bottom-0 flex max-h-[92dvh] min-h-[55dvh] flex-col overflow-hidden rounded-t-[10px] border border-line bg-surface pb-[env(safe-area-inset-bottom)] shadow-[0_18px_60px_rgba(23,34,29,0.22)] sm:inset-y-0 sm:left-auto sm:right-0 sm:max-h-none sm:w-[min(460px,calc(100vw-32px))] sm:rounded-none sm:rounded-l-[10px]"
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

        {storageNotice ? (
          <div
            className={
              storageNotice.code === "invalid_data"
                ? "mx-5 mt-3 rounded-[6px] border border-warning/30 bg-warning-soft px-3 py-2 text-[11px] leading-5 text-warning-strong sm:mx-6"
                : "mx-5 mt-3 rounded-[6px] border border-line bg-surface-strong px-3 py-2 text-[11px] leading-5 text-ink-muted sm:mx-6"
            }
            role={
              storageNotice.code === "invalid_data" ? "alert" : "status"
            }
          >
            {storageNotice.message}
          </div>
        ) : null}

        {todos.length === 0 ? (
          <DirectionTodoEmptyState
            onGoToDirections={onGoToDirections}
          />
        ) : (
          <>
            <DirectionTodoToolbar
              query={query}
              sort={sort}
              visibleCount={visibleTodos.length}
              totalCount={todos.length}
              onQueryChange={setQuery}
              onSortChange={setSort}
              onExport={exportMarkdown}
            />
            <DirectionTodoClearAction
              count={todos.length}
              onClear={() => {
                onClear();
                setUndo(null);
              }}
            />

            {visibleTodos.length === 0 ? (
              <div className="flex flex-1 flex-col items-center justify-center px-6 py-10 text-center">
                <p className="text-sm font-semibold text-ink">
                  没有匹配的待办
                </p>
                <p className="mt-1 text-xs leading-5 text-ink-muted">
                  尝试更短的关键词，或清除搜索查看全部事项。
                </p>
                <button
                  type="button"
                  onClick={() => setQuery("")}
                  className="mt-4 inline-flex min-h-10 items-center gap-1.5 rounded-[6px] border border-line bg-surface px-3 text-xs font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/35"
                >
                  <RotateCcw
                    size={13}
                    strokeWidth={1.8}
                    aria-hidden="true"
                  />
                  清除搜索
                </button>
              </div>
            ) : (
              <div
                className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain px-4 py-4 sm:px-5"
                role="list"
                aria-label="方向待办列表"
              >
                {visibleTodos.map((todo) => (
                  <DirectionTodoItem
                    key={todo.id}
                    todo={todo}
                    availability={availabilityByJobId[todo.jobId]}
                    currentUrl={currentUrl}
                    onRemove={removeTodo}
                    onStatusChange={onStatusChange}
                    onNavigate={onClose}
                    onMoveFocus={focusAdjacentTodo}
                    onRetryAvailability={onRetryAvailability}
                  />
                ))}
              </div>
            )}

            {undo ? (
              <DirectionTodoUndoBar
                undo={undo}
                onUndo={restoreRemovedTodo}
              />
            ) : null}
          </>
        )}
      </aside>
    </div>
  );
  return typeof document === "undefined"
    ? panel
    : createPortal(panel, document.body);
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

function restoreTodoTrigger(previous: HTMLElement | null) {
  if (previous?.isConnected && isVisibleElement(previous)) {
    previous.focus({ preventScroll: true });
    return;
  }
  const fallback = Array.from(
    document.querySelectorAll<HTMLElement>(
      'button[aria-label="打开方向待办"]',
    ),
  ).find(isVisibleElement);
  fallback?.focus({ preventScroll: true });
}

function isVisibleElement(element: HTMLElement): boolean {
  const box = element.getBoundingClientRect();
  const style = getComputedStyle(element);
  return (
    box.width > 0 &&
    box.height > 0 &&
    style.display !== "none" &&
    style.visibility !== "hidden"
  );
}

import { ArrowUpDown, Download, Search, X } from "lucide-react";

import type { DirectionTodoSort } from "../../lib/directionTodos";

interface DirectionTodoToolbarProps {
  query: string;
  sort: DirectionTodoSort;
  visibleCount: number;
  totalCount: number;
  onQueryChange: (value: string) => void;
  onSortChange: (value: DirectionTodoSort) => void;
  onExport: () => void;
}

export function DirectionTodoToolbar({
  query,
  sort,
  visibleCount,
  totalCount,
  onQueryChange,
  onSortChange,
  onExport,
}: DirectionTodoToolbarProps) {
  return (
    <div className="space-y-3 border-b border-line px-5 py-3 sm:px-6">
      <div>
        <label
          htmlFor="direction-todo-search"
          className="text-[10px] font-medium text-ink-faint"
        >
          搜索待办
        </label>
        <div className="relative mt-1">
          <Search
            size={14}
            strokeWidth={1.8}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint"
            aria-hidden="true"
          />
          <input
            id="direction-todo-search"
            type="search"
            value={query}
            onChange={(event) => onQueryChange(event.target.value)}
            placeholder="搜索标题、主题、关键词或论文"
            className="min-h-10 w-full rounded-[6px] border border-line bg-surface py-2 pl-9 pr-10 text-xs text-ink placeholder:text-ink-faint focus-visible:border-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/20"
          />
          {query ? (
            <button
              type="button"
              onClick={() => onQueryChange("")}
              className="absolute right-0 top-0 grid h-10 w-10 place-items-center rounded-[6px] text-ink-faint hover:bg-surface-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/35"
              aria-label="清除待办搜索"
              title="清除搜索"
            >
              <X size={14} strokeWidth={1.8} aria-hidden="true" />
            </button>
          ) : null}
        </div>
      </div>

      <div className="grid min-w-0 grid-cols-2 gap-2">
        <label className="min-w-0 text-[10px] font-medium text-ink-faint">
          状态与排序
          <span className="relative mt-1 block">
            <ArrowUpDown
              size={13}
              strokeWidth={1.8}
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-faint"
              aria-hidden="true"
            />
            <select
              value={sort}
              onChange={(event) =>
                onSortChange(
                  event.target.value as DirectionTodoSort,
                )
              }
              className="min-h-10 w-full appearance-none rounded-[6px] border border-line bg-surface py-2 pl-8 pr-7 text-xs text-ink focus-visible:border-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/20"
              aria-label="待办排序"
            >
              <option value="added">加入时间</option>
              <option value="status">状态</option>
            </select>
          </span>
        </label>
        <button
          type="button"
          onClick={onExport}
          className="mt-[18px] inline-flex min-h-10 min-w-0 items-center justify-center gap-1.5 rounded-[6px] border border-line bg-surface px-2 text-[11px] font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/35"
        >
          <Download size={13} strokeWidth={1.8} aria-hidden="true" />
          <span className="truncate">导出 Markdown</span>
        </button>
      </div>
      <p className="text-[10px] leading-4 text-ink-faint" aria-live="polite">
        当前显示 {visibleCount} / 共 {totalCount} 项
      </p>
    </div>
  );
}

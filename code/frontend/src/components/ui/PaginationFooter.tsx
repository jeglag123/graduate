import { ChevronDown } from "lucide-react";
import type { RefObject } from "react";

import { formatNumber } from "../../lib/format";

interface PaginationFooterProps {
  visibleCount: number;
  totalCount: number;
  pageSize: number;
  onShowMore: () => void;
  pageSizeOptions?: readonly number[];
  onPageSizeChange?: (value: number) => void;
  moreLabel?: string;
  autoLoad?: {
    mode: "observer" | "manual";
    sentinelRef: RefObject<HTMLDivElement | null>;
  };
}

export function PaginationFooter({
  visibleCount,
  totalCount,
  pageSize,
  onShowMore,
  pageSizeOptions,
  onPageSizeChange,
  moreLabel,
  autoLoad,
}: PaginationFooterProps) {
  const hasMore = visibleCount < totalCount;
  return (
    <div className="flex min-w-0 flex-col gap-3 border-t border-line bg-surface-strong px-5 py-3 text-[11px] text-ink-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
      <p className="leading-5" aria-live="polite">
        当前显示 {formatNumber(visibleCount)} / 共{" "}
        {formatNumber(totalCount)} 条
      </p>
      <div className="flex min-w-0 flex-wrap items-center gap-2">
        {pageSizeOptions && onPageSizeChange ? (
          <label className="inline-flex min-h-10 min-w-0 items-center gap-2 rounded-[6px] border border-line bg-surface px-2.5">
            <span className="whitespace-nowrap">显示条数</span>
            <select
              value={pageSize}
              onChange={(event) =>
                onPageSizeChange(Number(event.target.value))
              }
              className="min-h-10 min-w-12 bg-transparent text-xs tabular-nums text-ink outline-none"
            >
              {pageSizeOptions.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {hasMore ? (
          autoLoad?.mode === "observer" ? (
            <div
              ref={autoLoad.sentinelRef}
              className="flex min-h-10 items-center justify-center px-3 text-[10px] text-ink-faint"
              role="status"
              aria-live="polite"
            >
              继续下滑加载更多
            </div>
          ) : (
            <button
              type="button"
              onClick={onShowMore}
              className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[7px] border border-line bg-surface px-3 text-xs font-medium text-ink transition-colors hover:border-line-strong hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
            >
              {moreLabel ?? `加载更多 ${formatNumber(pageSize)} 条`}
              <ChevronDown
                size={13}
                strokeWidth={1.9}
                aria-hidden="true"
              />
            </button>
          )
        ) : (
          <span className="px-1 text-[10px] text-ink-faint">
            已显示全部
          </span>
        )}
      </div>
    </div>
  );
}

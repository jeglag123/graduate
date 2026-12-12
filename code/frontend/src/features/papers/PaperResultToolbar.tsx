import { RotateCcw } from "lucide-react";

import { formatNumber } from "../../lib/format";

interface PaperResultToolbarProps {
  visibleCount: number;
  filteredCount: number;
  totalCount: number;
  hasActiveFilters: boolean;
  onReset: () => void;
}

export function PaperResultToolbar({
  visibleCount,
  filteredCount,
  totalCount,
  hasActiveFilters,
  onReset,
}: PaperResultToolbarProps) {
  return (
    <div className="flex min-h-10 flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-strong px-5 py-2 text-[11px] text-ink-muted sm:px-6">
      <span aria-live="polite">
        当前显示 {formatNumber(visibleCount)} / 共{" "}
        {formatNumber(filteredCount)} 篇
        {filteredCount !== totalCount
          ? ` / 当前结果 ${formatNumber(totalCount)} 篇`
          : ""}
      </span>
      <div className="flex items-center gap-2">
        {hasActiveFilters ? (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-ink-muted hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
          >
            <RotateCcw size={12} strokeWidth={1.9} aria-hidden="true" />
            重置筛选
          </button>
        ) : null}
        <span>点击论文打开详情</span>
      </div>
    </div>
  );
}

import {
  FileSearch,
  RotateCcw,
} from "lucide-react";

import type { Paper } from "../../types/api";

export function EmptyPaperState({
  papers,
  hasActiveFilters,
  onReset,
}: {
  papers: readonly Paper[];
  hasActiveFilters: boolean;
  onReset: () => void;
}) {
  return (
    <div className="px-5 py-12 text-center sm:px-6">
      <FileSearch
        size={25}
        strokeWidth={1.6}
        className="mx-auto text-ink-faint"
        aria-hidden="true"
      />
      <p className="mt-3 text-sm font-medium text-ink">
        {papers.length === 0 ? "当前结果没有论文" : "没有匹配的论文"}
      </p>
      <p className="mt-1 text-xs leading-5 text-ink-muted">
        {papers.length === 0
          ? "可以扩大年份范围或提高每源返回上限后重新检索。"
          : "调整年份、来源、引用数或完整度条件后重试。"}
      </p>
      {papers.length > 0 && hasActiveFilters ? (
        <button
          type="button"
          onClick={onReset}
          className="mt-4 inline-flex min-h-10 items-center gap-1 rounded-[7px] border border-line bg-surface px-3 text-xs font-medium text-ink hover:border-line-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
        >
          <RotateCcw size={13} strokeWidth={1.9} aria-hidden="true" />
          清除筛选
        </button>
      ) : null}
    </div>
  );
}

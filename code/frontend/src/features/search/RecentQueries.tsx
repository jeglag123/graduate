import { Clock3, RotateCcw, Trash2 } from "lucide-react";

import { Button } from "../../components/ui/Button";
import { formatRelativeTime } from "../../lib/format";
import type { RecentSearch } from "../../types/api";

interface RecentQueriesProps {
  entries: RecentSearch[];
  onSelect: (entry: RecentSearch) => void;
  onClear: () => void;
}

export function RecentQueries({
  entries,
  onSelect,
  onClear,
}: RecentQueriesProps) {
  return (
    <section
      className="workspace-side-section"
      aria-labelledby="recent-queries-heading"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2
            id="recent-queries-heading"
            className="text-sm font-semibold text-ink"
          >
            最近查询
          </h2>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            仅保存在当前浏览器
          </p>
        </div>
        {entries.length > 0 ? (
          <Button
            variant="ghost"
            size="sm"
            className="px-2"
            onClick={onClear}
            aria-label="清空最近查询"
            title="清空最近查询"
            leadingIcon={
              <Trash2 size={13} strokeWidth={1.8} aria-hidden="true" />
            }
          >
            <span className="sr-only">清空</span>
          </Button>
        ) : null}
      </div>

      {entries.length === 0 ? (
        <div className="mt-4 rounded-[6px] border border-dashed border-line-strong px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-medium text-ink-muted">
            <Clock3 size={14} strokeWidth={1.8} aria-hidden="true" />
            还没有查询记录
          </div>
          <p className="mt-1.5 text-[11px] leading-5 text-ink-faint">
            完成第一次检索后，可在这里快速恢复检索条件。
          </p>
        </div>
      ) : (
        <ul className="mt-2 divide-y divide-line">
          {entries.map((entry) => (
            <li key={entry.id}>
              <button
                type="button"
                onClick={() => onSelect(entry)}
                className="group flex w-full items-start justify-between gap-3 py-3 text-left outline-none transition-colors duration-150 hover:text-accent focus-visible:ring-2 focus-visible:ring-accent/45"
                aria-label={
                  entry.jobId
                    ? `恢复最近任务：${entry.topic}`
                    : `载入最近查询：${entry.topic}`
                }
              >
                <span className="min-w-0">
                  <span className="block truncate text-xs font-semibold text-ink group-hover:text-accent">
                    {entry.topic}
                  </span>
                  <span className="mt-1 block text-[11px] leading-4 text-ink-muted">
                    {entry.startYear}–{entry.endYear} · {entry.sources.length} 个来源 · 每源 {entry.limitPerSource}
                  </span>
                </span>
                <span className="flex shrink-0 items-center gap-1 text-[11px] text-ink-faint">
                  <RotateCcw size={12} strokeWidth={1.8} aria-hidden="true" />
                  {entry.jobId ? "恢复" : formatRelativeTime(entry.createdAt)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

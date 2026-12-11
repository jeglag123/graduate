import { useId, type ReactNode } from "react";
import { BarChart3 } from "lucide-react";

interface ChartFrameProps {
  title: string;
  description: string;
  children: ReactNode;
  action?: ReactNode;
  isEmpty?: boolean;
  emptyTitle?: string;
  emptyMessage?: string;
}

export function ChartFrame({
  title,
  description,
  children,
  action,
  isEmpty = false,
  emptyTitle = "暂无可视化数据",
  emptyMessage = "当前结果没有足够字段生成这张图，可查看下方表格或调整检索条件。",
}: ChartFrameProps) {
  const headingId = useId();
  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby={headingId}
    >
      <div className="flex flex-col gap-3 border-b border-line px-5 py-4 sm:flex-row sm:items-start sm:justify-between sm:px-6">
        <div className="min-w-0">
          <h2
            id={headingId}
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            {title}
          </h2>
          <p className="mt-1 max-w-[70ch] text-sm leading-6 text-ink-muted">
            {description}
          </p>
        </div>
        {action ? <div className="shrink-0">{action}</div> : null}
      </div>
      {isEmpty ? (
        <div className="px-5 py-10 text-center sm:px-6">
          <BarChart3
            size={24}
            strokeWidth={1.6}
            className="mx-auto text-ink-faint"
            aria-hidden="true"
          />
          <p className="mt-3 text-sm font-medium text-ink">{emptyTitle}</p>
          <p className="mx-auto mt-1 max-w-[52ch] text-xs leading-5 text-ink-muted">
            {emptyMessage}
          </p>
        </div>
      ) : (
        <div className="min-w-0 px-2 py-4 sm:px-4">{children}</div>
      )}
    </section>
  );
}

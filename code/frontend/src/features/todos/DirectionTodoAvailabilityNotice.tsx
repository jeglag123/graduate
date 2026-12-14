import {
  AlertTriangle,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import {
  directionTodoAvailabilityLabel,
  type DirectionTodoAvailability,
} from "../../lib/directionTodoAvailability";

export function DirectionTodoAvailabilityNotice({
  availability,
  onRetry,
}: {
  availability?: DirectionTodoAvailability;
  onRetry: () => void;
}) {
  const label = directionTodoAvailabilityLabel(availability);
  if (!label) {
    return null;
  }
  const invalid = availability === "invalid";
  return (
    <div
      className={
        invalid
          ? "mt-3 flex flex-wrap items-center gap-2 rounded-[6px] border border-warning/30 bg-warning-soft px-2.5 py-2 text-[11px] leading-5 text-warning-strong"
          : "mt-3 flex flex-wrap items-center gap-2 rounded-[6px] border border-line bg-surface-strong px-2.5 py-2 text-[11px] leading-5 text-ink-muted"
      }
      role={invalid ? "alert" : "status"}
    >
      {invalid ? (
        <AlertTriangle
          size={13}
          strokeWidth={1.8}
          className="shrink-0"
          aria-hidden="true"
        />
      ) : (
        <LoaderCircle
          size={13}
          strokeWidth={1.8}
          className={
            availability === "checking"
              ? "shrink-0 animate-spin"
              : "shrink-0"
          }
          aria-hidden="true"
        />
      )}
      <span>{label}</span>
      {invalid ? (
        <span className="text-[10px]">
          原任务不存在或结果已过期；失效任务仅保留关键词复制。
        </span>
      ) : null}
      {availability === "unverified" ? (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex min-h-10 items-center gap-1 rounded-[4px] px-2 text-[10px] font-medium text-accent-strong hover:bg-accent-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/35"
        >
          <RefreshCw size={11} strokeWidth={1.8} aria-hidden="true" />
          重新校验
        </button>
      ) : null}
    </div>
  );
}

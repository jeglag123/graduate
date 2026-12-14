import { useState } from "react";
import { Trash2 } from "lucide-react";

export function DirectionTodoClearAction({
  count,
  onClear,
}: {
  count: number;
  onClear: () => void;
}) {
  const [confirming, setConfirming] = useState(false);
  return (
    <div className="flex min-h-10 flex-wrap items-center justify-end gap-2 border-b border-line px-5 py-1.5 sm:px-6">
      {confirming ? (
        <div
          className="flex w-full flex-wrap items-center justify-between gap-2 rounded-[6px] border border-danger/25 bg-danger-soft px-2.5 py-2 text-[10px] leading-4 text-danger-strong"
          role="alert"
        >
          <span>确认清空 {count} 项待办？清空后无法撤销。</span>
          <span className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setConfirming(false)}
              className="min-h-10 rounded-[4px] px-3 font-medium hover:bg-surface/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
            >
              取消
            </button>
            <button
              type="button"
              onClick={() => {
                onClear();
                setConfirming(false);
              }}
              className="min-h-10 rounded-[4px] bg-danger px-3 font-semibold text-white hover:bg-danger-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
            >
              确认清空
            </button>
          </span>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setConfirming(true)}
          className="inline-flex min-h-10 items-center gap-1.5 rounded-[5px] px-2 text-[11px] font-medium text-danger-strong hover:bg-danger-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/35"
        >
          <Trash2 size={13} strokeWidth={1.8} aria-hidden="true" />
          清空待办
        </button>
      )}
    </div>
  );
}

import { BookmarkX, BookOpen } from "lucide-react";

export function DirectionTodoEmptyState({
  onGoToDirections,
}: {
  onGoToDirections: () => void;
}) {
  return (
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
      <button
        type="button"
        onClick={onGoToDirections}
        className="mt-5 inline-flex min-h-10 items-center justify-center gap-2 rounded-[6px] bg-accent px-4 text-xs font-semibold text-white hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2"
      >
        <BookOpen size={14} strokeWidth={1.8} aria-hidden="true" />
        前往方向页
      </button>
      <p className="mt-2 text-[10px] leading-4 text-ink-faint">
        尚未生成分析时，将返回检索区完成检索或打开离线演示。
      </p>
    </div>
  );
}

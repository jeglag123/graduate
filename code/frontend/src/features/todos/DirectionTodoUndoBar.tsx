import { Check } from "lucide-react";

import type { DirectionTodoUndo } from "../../lib/directionTodos";

export function DirectionTodoUndoBar({
  undo,
  onUndo,
}: {
  undo: DirectionTodoUndo;
  onUndo: () => void;
}) {
  return (
    <div
      className="flex min-h-12 shrink-0 flex-wrap items-center justify-between gap-2 border-t border-line bg-ink px-4 py-2 text-white sm:px-5"
      role="status"
    >
      <span className="flex min-w-0 items-center gap-2 text-[11px]">
        <Check
          size={14}
          strokeWidth={1.8}
          className="shrink-0 text-growth"
          aria-hidden="true"
        />
        <span className="break-words">
          已移除“{undo.todo.title}”
        </span>
      </span>
      <button
        type="button"
        onClick={onUndo}
        className="min-h-10 shrink-0 rounded-[5px] border border-white/25 px-3 text-[11px] font-semibold text-white hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60"
      >
        撤销移除
      </button>
    </div>
  );
}

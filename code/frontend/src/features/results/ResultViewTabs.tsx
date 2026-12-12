import { useRef, type KeyboardEvent } from "react";

import type { AnalysisViewId } from "../../types/api";
import { RESULT_VIEW_DEFINITIONS } from "../../lib/viewRegistry";

interface ResultViewTabsProps {
  activeView: AnalysisViewId;
  onChange: (view: AnalysisViewId) => void;
}

export function ResultViewTabs({
  activeView,
  onChange,
}: ResultViewTabsProps) {
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);

  function handleKeyDown(
    event: KeyboardEvent<HTMLButtonElement>,
    index: number,
  ) {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % RESULT_VIEW_DEFINITIONS.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex =
        (index - 1 + RESULT_VIEW_DEFINITIONS.length) %
        RESULT_VIEW_DEFINITIONS.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = RESULT_VIEW_DEFINITIONS.length - 1;
    }
    if (nextIndex === null) {
      return;
    }
    event.preventDefault();
    const next = RESULT_VIEW_DEFINITIONS[nextIndex];
    onChange(next.id);
    buttonRefs.current[nextIndex]?.focus();
  }

  return (
    <div
      className="result-view-tabs rounded-[8px] border border-line bg-surface p-1"
      role="tablist"
      aria-label="结果视图"
      data-layout="scroll"
    >
      {RESULT_VIEW_DEFINITIONS.map((view, index) => {
        const Icon = view.icon;
        const selected = view.id === activeView;
        return (
          <button
            key={view.id}
            ref={(node) => {
              buttonRefs.current[index] = node;
            }}
            id={`result-tab-${view.id}`}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={
              selected ? `result-panel-${view.id}` : undefined
            }
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(view.id)}
            onKeyDown={(event) => handleKeyDown(event, index)}
            className={[
              "result-view-tab inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[6px] px-2 text-xs font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55",
              selected
                ? "bg-accent-soft text-accent-strong"
                : "text-ink-muted hover:bg-surface-strong hover:text-ink",
            ].join(" ")}
          >
            <Icon size={15} strokeWidth={1.8} aria-hidden="true" />
            {view.label}
          </button>
        );
      })}
    </div>
  );
}

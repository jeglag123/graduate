import { ArrowUpRight } from "lucide-react";

import type { AnalysisViewId } from "../../types/api";
import { ANALYSIS_VIEWS } from "../../lib/viewRegistry";

interface AnalysisNavigationProps {
  onSelect?: (view: Exclude<AnalysisViewId, "overview">) => void;
  available?: boolean;
}

export function AnalysisNavigation({
  onSelect,
  available = false,
}: AnalysisNavigationProps) {
  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="analysis-navigation-heading"
    >
      <div className="border-b border-line px-5 py-5 sm:px-6">
        <h2
          id="analysis-navigation-heading"
          className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
        >
          分析视图
        </h2>
        <p className="mt-1 text-sm leading-6 text-ink-muted">
          从概览进入可核查的趋势、网络、选题与论文详情。
        </p>
      </div>
      <ul className="divide-y divide-line">
        {ANALYSIS_VIEWS.map((view) => {
          const Icon = view.icon;
          return (
            <li key={view.id}>
              <button
                type="button"
                onClick={() => onSelect?.(view.id)}
                disabled={!available}
                className={[
                  "flex w-full items-start gap-3 px-5 py-4 text-left transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent/45 sm:px-6",
                  available
                    ? "group hover:bg-surface-strong"
                    : "cursor-default",
                ].join(" ")}
                aria-label={
                  available
                  ? `打开${view.navigationLabel}`
                    : `${view.navigationLabel}暂不可用`
                }
              >
                <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-[6px] border border-line bg-surface text-ink-muted transition-colors duration-150 group-hover:border-accent/20 group-hover:bg-accent-soft group-hover:text-accent">
                  <Icon size={16} strokeWidth={1.8} aria-hidden="true" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center justify-between gap-3">
                    <span className="text-sm font-semibold text-ink">
                      {view.navigationLabel}
                    </span>
                    <ArrowUpRight
                      size={14}
                      strokeWidth={1.8}
                      className="text-ink-faint"
                      aria-hidden="true"
                    />
                  </span>
                  <span className="mt-1 block text-xs leading-5 text-ink-muted">
                    {view.description}
                  </span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

import {
  ArrowUpRight,
  GitBranch,
  Lightbulb,
  LockKeyhole,
  Network,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";

import type { AnalysisViewId } from "../../types/api";

interface AnalysisViewDefinition {
  id: Exclude<AnalysisViewId, "overview">;
  label: string;
  description: string;
  icon: LucideIcon;
}

export const ANALYSIS_VIEWS: AnalysisViewDefinition[] = [
  {
    id: "trends",
    label: "趋势与增长",
    description: "年度论文量、新兴词与增长窗口",
    icon: TrendingUp,
  },
  {
    id: "keywords",
    label: "关键词脉络",
    description: "高频词、共现关系与代表论文",
    icon: Network,
  },
  {
    id: "citations",
    label: "引用网络",
    description: "核心节点、引用方向与覆盖诊断",
    icon: GitBranch,
  },
  {
    id: "topics",
    label: "选题线索",
    description: "明示指标支撑的候选研究方向",
    icon: Lightbulb,
  },
];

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
          当前概览保留完整分析数据，图表与论文详情按 Batch 17 接口接入。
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
                    ? `打开${view.label}`
                    : `${view.label}将在 Batch 17 接入`
                }
              >
                <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-[6px] border border-line bg-surface text-ink-muted transition-colors duration-150 group-hover:border-accent/20 group-hover:bg-accent-soft group-hover:text-accent">
                  <Icon size={16} strokeWidth={1.8} aria-hidden="true" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center justify-between gap-3">
                    <span className="text-sm font-semibold text-ink">
                      {view.label}
                    </span>
                    {available ? (
                      <ArrowUpRight
                        size={14}
                        strokeWidth={1.8}
                        className="text-ink-faint"
                        aria-hidden="true"
                      />
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-[5px] border border-line bg-surface-strong px-1.5 py-0.5 text-[10px] font-medium text-ink-faint">
                        <LockKeyhole
                          size={10}
                          strokeWidth={1.9}
                          aria-hidden="true"
                        />
                        Batch 17
                      </span>
                    )}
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

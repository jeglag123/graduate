import { AlertTriangle, ListChecks } from "lucide-react";

import { formatNumber } from "../../lib/format";
import type { SearchResult } from "../../types/api";

interface AnalysisDiagnosticsProps {
  result: SearchResult;
}

export function AnalysisDiagnostics({
  result,
}: AnalysisDiagnosticsProps) {
  const errors = Object.entries(result.diagnostics?.errors ?? {});
  const readinessMessages =
    result.diagnostics?.readiness_messages ?? [];
  const totalPapers = result.totals?.papers ?? result.summary.unique_count;
  const totalKeywords =
    result.totals?.keywords ?? result.keywords.length;
  const paperLimited = totalPapers > result.papers.length;
  const keywordLimited =
    totalKeywords > result.keywords.length;

  if (
    errors.length === 0 &&
    !paperLimited &&
    !keywordLimited &&
    readinessMessages.length === 0
  ) {
    return null;
  }

  return (
    <section
      className="workspace-panel border-warning/30 bg-warning-soft px-5 py-4 sm:px-6"
      aria-labelledby="analysis-diagnostics-heading"
    >
      <div className="flex items-start gap-2.5">
        <AlertTriangle
          size={17}
          strokeWidth={1.8}
          className="mt-0.5 shrink-0 text-warning-strong"
          aria-hidden="true"
        />
        <div className="min-w-0">
          <h2
            id="analysis-diagnostics-heading"
            className="text-sm font-semibold text-warning-strong"
          >
            {errors.length > 0 ? "分析组件异常" : "结果已按上限截取"}
          </h2>
          {errors.length > 0 ? (
            <ul className="mt-2 space-y-1.5 text-xs leading-5 text-ink-muted">
              {errors.map(([component, message]) => (
                <li key={component}>
                  <span className="font-medium text-ink">
                    {component}
                  </span>
                  ：{message}
                </li>
              ))}
            </ul>
          ) : null}
          {paperLimited || keywordLimited ? (
            <p className="mt-2 text-xs leading-5 text-ink-muted">
              {paperLimited
                ? `论文显示 ${formatNumber(result.papers.length)} / ${formatNumber(totalPapers)} 条`
                : ""}
              {paperLimited && keywordLimited ? "；" : ""}
              {keywordLimited
                ? `关键词显示 ${formatNumber(result.keywords.length)} / ${formatNumber(totalKeywords)} 条`
                : ""}
              。导出报告仍使用完整分析结果。
            </p>
          ) : null}
          {readinessMessages.length > 0 ? (
            <div className="mt-2 flex items-start gap-1.5 text-xs leading-5 text-ink-muted">
              <ListChecks
                size={13}
                strokeWidth={1.8}
                className="mt-1 shrink-0"
                aria-hidden="true"
              />
              <span>
                {readinessMessages.join(" ")}
              </span>
            </div>
          ) : null}
        </div>
      </div>
    </section>
  );
}

import {
  CopyCheck,
  Database,
  FileStack,
  GitBranch,
} from "lucide-react";

import { formatNumber, formatPercent } from "../../lib/format";
import { buildSourceHealthView } from "../../lib/sourceHealth";
import type {
  AnalysisViewId,
  Paper,
  SearchResult,
} from "../../types/api";
import { AnalysisNavigation } from "../analysis/AnalysisNavigation";
import { CorePaperList } from "../papers/CorePaperList";

interface ResultsOverviewProps {
  result: SearchResult;
  onSelectView: (view: AnalysisViewId) => void;
  onSelectPaper: (paper: Paper) => void;
}

export function ResultsOverview({
  result,
  onSelectView,
  onSelectPaper,
}: ResultsOverviewProps) {
  const summary = result.summary;
  const sourceHealth = buildSourceHealthView(result.sources);
  const sourceDetail =
    sourceHealth.rows.length > 0
      ? sourceHealth.summaryText
      : "含成功、空结果与失败";
  const metrics = [
    {
      label: "去重论文",
      value: formatNumber(
        summary.deduplicated_count ?? summary.unique_count,
      ),
      detail:
        `抓取 ${formatNumber(summary.fetched_count ?? summary.total_count)} 篇` +
        ` · 质量保留 ${formatNumber(
          summary.quality_retained_count ?? summary.total_count,
        )} 篇`,
      icon: FileStack,
      tone: "text-accent",
    },
    {
      label: "数据来源",
      value: formatNumber(summary.source_count),
      detail: sourceDetail,
      icon: Database,
      tone: "text-growth-strong",
    },
    {
      label: "引用覆盖",
      value: formatNumber(summary.citation_edge_count),
      detail: `${formatNumber(summary.citation_record_count)} 条记录 · ${formatNumber(summary.unmatched_citation_count)} 条未匹配`,
      icon: GitBranch,
      tone: "text-citation-strong",
    },
    {
      label: "重复率",
      value: formatPercent(summary.duplicate_rate),
      detail: `${formatNumber(summary.duplicate_count)} 篇重复`,
      icon: CopyCheck,
      tone: "text-warning-strong",
    },
  ];

  return (
    <div className="space-y-5">
      <section className="workspace-panel overflow-hidden">
        <dl className="grid gap-x-5 gap-y-5 px-5 py-5 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
          {metrics.map((metric) => {
            const Icon = metric.icon;
            return (
              <div key={metric.label} className="min-w-0">
                <dt className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
                  <Icon
                    size={14}
                    strokeWidth={1.8}
                    className={metric.tone}
                    aria-hidden="true"
                  />
                  {metric.label}
                </dt>
                <dd className="mt-2 text-[26px] font-semibold leading-none tabular-nums tracking-[-0.025em] text-ink">
                  {metric.value}
                </dd>
                <dd className="mt-2 text-[11px] leading-4 text-ink-muted">
                  {metric.detail}
                </dd>
              </div>
            );
          })}
        </dl>
      </section>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.55fr)_minmax(280px,0.8fr)]">
        <CorePaperList
          papers={result.papers}
          onSelectPaper={onSelectPaper}
          onViewAll={() => onSelectView("papers")}
        />
        <div className="space-y-5">
          <AnalysisNavigation available onSelect={onSelectView} />
          <section className="workspace-panel px-5 py-5 sm:px-6">
            <h2 className="text-sm font-semibold text-ink">证据说明</h2>
            <ul className="mt-3 space-y-3 text-xs leading-5 text-ink-muted">
              <li>
                选题线索使用频次、增长、中心性和引用支持等明示指标，是启发式线索而不是统计结论。
              </li>
              <li>
                引用记录数、去重后的图唯一边数和未匹配记录分开统计。
              </li>
              <li>
                来源失败不会改写为 0 结果；空结果与失败在来源健康中分开显示。
              </li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

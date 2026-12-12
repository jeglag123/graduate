import { TREND_CATEGORY_LABELS, type KeywordMetric } from "../../lib/analysis";
import { formatGrowthRate, formatNumber } from "../../lib/format";
import type { GraphNode } from "../../types/api";
import { KEYWORD_CATEGORY_COLORS } from "../../charts/chartTokens";

interface KeywordNodeDetailProps {
  metric: KeywordMetric | null;
  node: GraphNode | null;
}

export function KeywordNodeDetail({
  metric,
  node,
}: KeywordNodeDetailProps) {
  if (!metric || !node) {
    return (
      <p className="mx-3 mt-3 border-t border-line pt-3 text-xs leading-5 text-ink-muted">
        选择一个节点查看详情；也可直接使用下方表格核对全部关键词。
      </p>
    );
  }
  return (
    <div className="mx-3 mt-3 border-t border-line pt-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex min-w-0 items-center gap-2 break-words text-sm font-semibold text-ink">
          <span
            className="h-2.5 w-2.5 shrink-0 rounded-full"
            style={{
              backgroundColor: KEYWORD_CATEGORY_COLORS[metric.category],
            }}
            aria-hidden="true"
          />
          {metric.term}
        </h3>
        <span className="text-[11px] text-ink-muted">
          {TREND_CATEGORY_LABELS[metric.category]}
        </span>
      </div>
      <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-2 text-[11px] sm:grid-cols-4">
        <NodeFact label="年度频次" value={formatNumber(metric.frequency)} />
        <NodeFact label="连接度" value={formatNumber(metric.degree)} />
        <NodeFact label="中心性" value={metric.centrality.toFixed(3)} />
        <NodeFact
          label="增长率"
          value={formatGrowthRate(metric.growthRate)}
        />
      </dl>
      <p className="mt-2 text-[10px] text-ink-faint">
        比较窗口 {metric.comparisonWindow} · 覆盖论文{" "}
        {formatNumber(metric.paperCount)} 篇
      </p>
    </div>
  );
}

function NodeFact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-ink-faint">{label}</dt>
      <dd className="mt-0.5 font-medium tabular-nums text-ink">{value}</dd>
    </div>
  );
}

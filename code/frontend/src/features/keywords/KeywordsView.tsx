import { useMemo, useState } from "react";
import { SlidersHorizontal } from "lucide-react";

import { ChartFrame } from "../../charts/ChartFrame";
import { KeywordScatterChart } from "../../charts/KeywordScatterChart";
import { NetworkGraph } from "../../charts/NetworkGraph";
import {
  buildKeywordMetrics,
  filterGraph,
  graphNodeId,
  graphNodeLabel,
  TREND_CATEGORY_LABELS,
  type KeywordMetric,
  type TrendCategory,
} from "../../lib/analysis";
import { formatGrowthRate, formatNumber } from "../../lib/format";
import type {
  GraphNode,
  SearchResult,
} from "../../types/api";

interface KeywordsViewProps {
  result: SearchResult;
}

type CategoryFilter = "all" | TrendCategory;

export function KeywordsView({ result }: KeywordsViewProps) {
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [maxNodes, setMaxNodes] = useState(16);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const metrics = useMemo(
    () =>
      buildKeywordMetrics(
        result.keywords,
        result.graphs.keywords,
        result.trend,
      ),
    [result.keywords, result.graphs.keywords, result.trend],
  );
  const filteredMetrics =
    category === "all"
      ? metrics
      : metrics.filter((metric) => metric.category === category);
  const allowedTerms = new Set(
    filteredMetrics.map((metric) => metric.term),
  );
  const graph = filterGraph(result.graphs.keywords, {
    maxNodes,
    allowedTerms,
  });
  const selectedNode =
    graph.nodes.find((node) => graphNodeId(node) === selectedId) ?? null;
  const selectedMetric = selectedNode
    ? metrics.find(
        (metric) => metric.term === graphNodeLabel(selectedNode),
      ) ?? null
    : null;

  return (
    <div className="space-y-5">
      <ChartFrame
        title="关键词频次与中心性"
        description="横轴是年度总频次，纵轴是共现图度中心性，圆点大小表示覆盖论文数。筛选只影响当前视图，不改变结果数据。"
        action={
          <CategorySelect value={category} onChange={setCategory} />
        }
        isEmpty={filteredMetrics.length === 0}
        emptyTitle="当前筛选没有关键词"
        emptyMessage="可以切换到“全部”分类，或返回检索页扩大数据范围。"
      >
        <KeywordScatterChart data={filteredMetrics.slice(0, 40)} />
      </ChartFrame>

      <ChartFrame
        title="关键词共现网络"
        description="节点按连接度优先展示。选择节点可查看频次、中心性和增长依据，完整数据保留在表格中。"
        action={
          <NodeLimitSelect
            value={maxNodes}
            onChange={setMaxNodes}
          />
        }
        isEmpty={graph.nodes.length === 0}
        emptyTitle="没有可展示的共现节点"
        emptyMessage="当前结果没有形成关键词共现边，或筛选条件排除了全部节点。"
      >
        <NetworkGraph
          nodes={graph.nodes}
          edges={graph.edges}
          selectedId={selectedId}
          onSelect={(node) => setSelectedId(graphNodeId(node))}
          ariaLabel="关键词共现网络"
        />
        <KeywordNodeDetail
          metric={selectedMetric}
          node={selectedNode}
        />
      </ChartFrame>

      <KeywordTable metrics={filteredMetrics} />
    </div>
  );
}

function CategorySelect({
  value,
  onChange,
}: {
  value: CategoryFilter;
  onChange: (value: CategoryFilter) => void;
}) {
  return (
    <label className="inline-flex min-h-10 items-center gap-2 rounded-[6px] border border-line bg-surface px-2.5 text-xs text-ink-muted">
      <SlidersHorizontal
        size={13}
        strokeWidth={1.8}
        aria-hidden="true"
      />
      <span className="sr-only">趋势分类筛选</span>
      <select
        value={value}
        onChange={(event) =>
          onChange(event.target.value as CategoryFilter)
        }
        className="min-h-10 min-w-10 bg-transparent text-xs text-ink outline-none"
      >
        <option value="all">全部分类</option>
        <option value="emerging">新兴</option>
        <option value="rising">上升</option>
        <option value="stable">稳定</option>
        <option value="declining">下降</option>
        <option value="insufficient">数据不足</option>
      </select>
    </label>
  );
}

function NodeLimitSelect({
  value,
  onChange,
}: {
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <label className="inline-flex min-h-10 items-center gap-2 rounded-[6px] border border-line bg-surface px-2.5 text-xs text-ink-muted">
      <span>节点上限</span>
      <select
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="min-h-10 min-w-10 bg-transparent text-xs tabular-nums text-ink outline-none"
      >
        <option value={10}>10</option>
        <option value={16}>16</option>
        <option value={24}>24</option>
      </select>
    </label>
  );
}

function KeywordNodeDetail({
  metric,
  node,
}: {
  metric: KeywordMetric | null;
  node: GraphNode | null;
}) {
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
        <h3 className="break-words text-sm font-semibold text-ink">
          {metric.term}
        </h3>
        <span className="text-[11px] text-ink-muted">
          {TREND_CATEGORY_LABELS[metric.category]}
        </span>
      </div>
      <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-2 text-[11px] sm:grid-cols-4">
        <NodeFact label="年度频次" value={formatNumber(metric.frequency)} />
        <NodeFact label="连接度" value={formatNumber(metric.degree)} />
        <NodeFact
          label="中心性"
          value={metric.centrality.toFixed(3)}
        />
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

function KeywordTable({ metrics }: { metrics: KeywordMetric[] }) {
  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="keyword-table-heading"
    >
      <div className="border-b border-line px-5 py-4 sm:px-6">
        <h2
          id="keyword-table-heading"
          className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
        >
          关键词数据表
        </h2>
        <p className="mt-1 text-sm leading-6 text-ink-muted">
          图表的可访问表格替代。移动端使用逐条列表，不要求横向滚动。
        </p>
      </div>
      {metrics.length === 0 ? (
        <p className="px-5 py-8 text-center text-xs text-ink-muted sm:px-6">
          当前筛选没有关键词记录。
        </p>
      ) : (
        <>
          <div className="hidden overflow-x-auto lg:block">
            <table className="w-full text-left text-xs">
              <caption className="sr-only">
                关键词频次、中心性、趋势分类与比较窗口
              </caption>
              <thead className="border-b border-line bg-surface-strong text-ink-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium sm:px-6">关键词</th>
                  <th className="px-3 py-2.5 font-medium">年度频次</th>
                  <th className="px-3 py-2.5 font-medium">连接度</th>
                  <th className="px-3 py-2.5 font-medium">中心性</th>
                  <th className="px-3 py-2.5 font-medium">趋势</th>
                  <th className="px-5 py-2.5 font-medium sm:px-6">窗口</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {metrics.map((metric) => (
                  <tr key={metric.term}>
                    <th
                      scope="row"
                      className="max-w-[260px] break-words px-5 py-3 font-medium text-ink sm:px-6"
                    >
                      {metric.term}
                    </th>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {formatNumber(metric.frequency)}
                    </td>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {formatNumber(metric.degree)}
                    </td>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {metric.centrality.toFixed(3)}
                    </td>
                    <td className="px-3 py-3 text-ink-muted">
                      {TREND_CATEGORY_LABELS[metric.category]}
                    </td>
                    <td className="px-5 py-3 tabular-nums text-ink-muted sm:px-6">
                      {metric.comparisonWindow}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="divide-y divide-line lg:hidden">
            {metrics.map((metric) => (
              <li key={metric.term} className="px-5 py-3">
                <div className="flex items-start justify-between gap-3">
                  <p className="break-words text-xs font-semibold text-ink">
                    {metric.term}
                  </p>
                  <span className="shrink-0 text-[10px] text-ink-muted">
                    {TREND_CATEGORY_LABELS[metric.category]}
                  </span>
                </div>
                <p className="mt-1 text-[11px] leading-5 text-ink-muted">
                  频次 {metric.frequency} · 连接度 {metric.degree} · 中心性{" "}
                  {metric.centrality.toFixed(3)} · 窗口{" "}
                  {metric.comparisonWindow}
                </p>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

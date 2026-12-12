import { useCallback, useMemo, useState } from "react";
import { SlidersHorizontal } from "lucide-react";

import { ChartFrame } from "../../charts/ChartFrame";
import { KEYWORD_CATEGORY_COLORS } from "../../charts/chartTokens";
import { KeywordScatterChart } from "../../charts/KeywordScatterChart";
import { NetworkGraph } from "../../charts/NetworkGraph";
import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import {
  buildKeywordMetrics,
  filterGraph,
  graphNodeId,
  graphNodeLabel,
  type TrendCategory,
} from "../../lib/analysis";
import { buildKeywordCsv, csvFileName } from "../../lib/csv";
import type { GraphNode, SearchResult } from "../../types/api";
import { KeywordNodeDetail } from "./KeywordNodeDetail";
import { KeywordTable } from "./KeywordTable";

interface KeywordsViewProps {
  result: SearchResult;
  jobId?: string;
}

type CategoryFilter = "all" | TrendCategory;

const KEYWORD_NODE_LIMIT = 16;
const KEYWORD_EDGE_LIMIT = 24;

export function KeywordsView({ result, jobId }: KeywordsViewProps) {
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [maxNodes, setMaxNodes] = useState(KEYWORD_NODE_LIMIT);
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
  const metricsByTerm = useMemo(
    () => new Map(metrics.map((metric) => [metric.term, metric])),
    [metrics],
  );
  const filteredMetrics = useMemo(
    () =>
      category === "all"
        ? metrics
        : metrics.filter((metric) => metric.category === category),
    [category, metrics],
  );
  const allowedTerms = useMemo(
    () => new Set(filteredMetrics.map((metric) => metric.term)),
    [filteredMetrics],
  );
  const graph = useMemo(
    () =>
      filterGraph(result.graphs.keywords, {
        maxNodes,
        maxEdges: KEYWORD_EDGE_LIMIT,
        allowedTerms,
      }),
    [result.graphs.keywords, maxNodes, allowedTerms],
  );
  const selectedNode =
    graph.nodes.find((node) => graphNodeId(node) === selectedId) ?? null;
  const selectedMetric = selectedNode
    ? metricsByTerm.get(graphNodeLabel(selectedNode)) ?? null
    : null;
  const colorForNode = useCallback(
    (node: GraphNode) =>
      KEYWORD_CATEGORY_COLORS[
        metricsByTerm.get(graphNodeLabel(node))?.category ?? "unclassified"
      ],
    [metricsByTerm],
  );

  return (
    <div className="space-y-5">
      <ChartFrame
        title="关键词频次与中心性"
        description="气泡位置表示年度频次与图中心性，面积表示覆盖论文数；颜色沿用网络图中的趋势分类。"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <CategorySelect value={category} onChange={setCategory} />
            {jobId ? (
              <CsvDownloadButton
                content={buildKeywordCsv(filteredMetrics)}
                filename={csvFileName(
                  jobId,
                  result.query.topic,
                  "keywords",
                )}
                label="关键词"
              />
            ) : null}
          </div>
        }
        isEmpty={filteredMetrics.length === 0}
        emptyTitle="当前筛选没有关键词"
        emptyMessage="可以切换到“全部分类”，或返回检索页扩大数据范围。"
      >
        <KeywordScatterChart data={filteredMetrics.slice(0, 40)} />
      </ChartFrame>

      <ChartFrame
        title="关键词共现网络"
        description="固定布局优先保留高权重共现关系，最多展示 16 个节点与 24 条边。悬停或选择节点可核对相邻关系。"
        action={<NodeLimitSelect value={maxNodes} onChange={setMaxNodes} />}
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
          variant="keyword"
          colorForNode={colorForNode}
          totalEdgeCount={graph.stats.candidateEdgeCount}
        />
        <KeywordNodeDetail metric={selectedMetric} node={selectedNode} />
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
      </select>
    </label>
  );
}

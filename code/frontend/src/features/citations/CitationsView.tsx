import { useCallback, useMemo, useState } from "react";
import { SlidersHorizontal } from "lucide-react";

import { ChartFrame } from "../../charts/ChartFrame";
import { CHART_COLORS } from "../../charts/chartTokens";
import { NetworkGraph } from "../../charts/NetworkGraph";
import type { NetworkLegendItem } from "../../charts/network/networkTypes";
import { selectNetworkEdges } from "../../charts/network/networkSelection";
import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import {
  filterGraph,
  graphNodeId,
  graphNodeLabel,
} from "../../lib/analysis";
import { buildCitationCsv, csvFileName } from "../../lib/csv";
import { rankedCitationDiagnostics } from "../../lib/diagnostics";
import { indexPapers } from "../../lib/paperCollection";
import type { GraphNode, SearchResult } from "../../types/api";
import { CitationDiagnostics } from "./CitationDiagnostics";
import { CitationMetrics } from "./CitationMetrics";
import { CitationNodeDetail } from "./CitationNodeDetail";
import { CitationTable } from "./CitationTable";

export { CitationTable } from "./CitationTable";

interface CitationsViewProps {
  result: SearchResult;
  jobId?: string;
}

const CITATION_NODE_LIMIT = 16;
const CITATION_EDGE_LIMIT = 36;

const CITATION_LEGEND: NetworkLegendItem[] = [
  { label: "被引核心", color: CHART_COLORS.citation },
  { label: "连接均衡", color: CHART_COLORS.accent },
  { label: "引用方偏多", color: CHART_COLORS.danger },
  { label: "引用边", color: CHART_COLORS.edge, shape: "line" },
];

export function CitationsView({ result, jobId }: CitationsViewProps) {
  const [maxNodes, setMaxNodes] = useState(CITATION_NODE_LIMIT);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const paperIndex = useMemo(
    () => indexPapers(result.papers),
    [result.papers],
  );
  const graph = useMemo(
    () =>
      filterGraph(result.graphs.citations, {
        maxNodes,
        maxEdges: CITATION_EDGE_LIMIT,
      }),
    [result.graphs.citations, maxNodes],
  );
  const tableEdges = useMemo(
    () =>
      selectNetworkEdges(
        graph.nodes,
        result.graphs.citations.edges,
        Number.MAX_SAFE_INTEGER,
      ).edges,
    [graph.nodes, result.graphs.citations.edges],
  );
  const selectedNode =
    graph.nodes.find((node) => graphNodeId(node) === selectedId) ?? null;
  const selectedPaper = selectedNode
    ? paperIndex.get(graphNodeId(selectedNode)) ?? null
    : null;
  const diagnostics = rankedCitationDiagnostics(
    result.diagnostics.unmatched_citation_reasons,
  );
  const topDiagnostic = diagnostics[0] ?? null;
  const emptyMessage = topDiagnostic
    ? `${topDiagnostic.explanation} ${topDiagnostic.suggestion}`
    : "引用记录未匹配到当前结果集中的论文。可扩大每源返回上限或增加数据来源。";
  const colorForNode = useCallback((node: GraphNode) => {
    const incoming = Number(node.in_degree) || 0;
    const outgoing = Number(node.out_degree) || 0;
    if (incoming > outgoing * 1.25) {
      return CHART_COLORS.citation;
    }
    if (outgoing > incoming * 1.25) {
      return CHART_COLORS.danger;
    }
    return CHART_COLORS.accent;
  }, []);
  const labelForNode = useCallback(
    (node: GraphNode) =>
      paperIndex.get(graphNodeId(node))?.title ?? graphNodeLabel(node),
    [paperIndex],
  );

  return (
    <div className="space-y-5">
      <CitationMetrics result={result} />

      <ChartFrame
        title="核心论文引用关系"
        description="箭头从引用论文指向被引论文；固定力导向布局保留方向、自环和连接度层级，最多展示 16 个节点与 36 条高权重边。"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <NodeLimitSelect value={maxNodes} onChange={setMaxNodes} />
            {jobId ? (
              <CsvDownloadButton
                content={buildCitationCsv(graph.edges, paperIndex)}
                filename={csvFileName(
                  jobId,
                  result.query.topic,
                  "citations",
                )}
                label="引用"
              />
            ) : null}
          </div>
        }
        isEmpty={graph.nodes.length === 0}
        emptyTitle="当前结果没有可匹配的引用关系"
        emptyMessage={emptyMessage}
      >
        <NetworkGraph
          nodes={graph.nodes}
          edges={graph.edges}
          selectedId={selectedId}
          onSelect={(node) => setSelectedId(graphNodeId(node))}
          directed
          ariaLabel="核心论文引用网络"
          labelForNode={labelForNode}
          variant="citation"
          colorForNode={colorForNode}
          legendItems={CITATION_LEGEND}
          totalEdgeCount={graph.stats.candidateEdgeCount}
        />
        <CitationNodeDetail node={selectedNode} paper={selectedPaper} />
      </ChartFrame>

      <CitationTable
        edges={tableEdges}
        papers={paperIndex}
        totalEdgeCount={result.graphs.citations.edges.length}
      />

      <CitationDiagnostics
        reasons={result.diagnostics.unmatched_citation_reasons}
      />
    </div>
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
      <SlidersHorizontal
        size={13}
        strokeWidth={1.8}
        aria-hidden="true"
      />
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

import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  CircleSlash2,
  GitBranch,
  Network,
} from "lucide-react";

import { ChartFrame } from "../../charts/ChartFrame";
import { NetworkGraph } from "../../charts/NetworkGraph";
import {
  filterGraph,
  graphNodeId,
  graphNodeLabel,
} from "../../lib/analysis";
import { formatNumber, formatPercent } from "../../lib/format";
import {
  indexPapers,
  paperDisplayTitle,
} from "../../lib/paper";
import type {
  GraphEdge,
  GraphNode,
  Paper,
  SearchResult,
} from "../../types/api";

interface CitationsViewProps {
  result: SearchResult;
}

export function CitationsView({ result }: CitationsViewProps) {
  const [maxNodes, setMaxNodes] = useState(16);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const paperIndex = useMemo(
    () => indexPapers(result.papers),
    [result.papers],
  );
  const graph = filterGraph(result.graphs.citations, { maxNodes });
  const selectedNode =
    graph.nodes.find((node) => graphNodeId(node) === selectedId) ?? null;
  const selectedPaper = selectedNode
    ? paperIndex.get(graphNodeId(selectedNode)) ?? null
    : null;
  const coverageDenominator = Math.max(
    1,
    result.summary.candidate_reference_count,
  );
  const matchedRate =
    result.summary.citation_record_count / coverageDenominator;

  return (
    <div className="space-y-5">
      <section className="workspace-panel overflow-hidden">
        <dl className="grid gap-5 px-5 py-5 sm:grid-cols-3 sm:px-6">
          <CitationMetric
            label="引用记录数"
            value={formatNumber(result.summary.citation_record_count)}
            detail={`候选 ${formatNumber(result.summary.candidate_reference_count)} 条`}
            icon={<Network size={14} strokeWidth={1.8} />}
          />
          <CitationMetric
            label="唯一边数"
            value={formatNumber(result.summary.citation_edge_count)}
            detail="按有向端点折叠"
            icon={<GitBranch size={14} strokeWidth={1.8} />}
          />
          <CitationMetric
            label="未匹配记录"
            value={formatNumber(result.summary.unmatched_citation_count)}
            detail="不进入引用图"
            icon={<CircleSlash2 size={14} strokeWidth={1.8} />}
          />
        </dl>
        <div className="border-t border-line px-5 py-4 sm:px-6">
          <div className="flex items-center justify-between gap-3 text-xs">
            <span className="text-ink-muted">当前结果集内引用匹配率</span>
            <span className="font-medium tabular-nums text-ink">
              {formatPercent(matchedRate)}
            </span>
          </div>
          <div
            className="mt-2 h-1.5 overflow-hidden rounded-[4px] bg-line"
            role="progressbar"
            aria-label="引用匹配率"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(matchedRate * 100)}
          >
            <div
              className="h-full rounded-[4px] bg-citation"
              style={{
                width: `${Math.max(0, Math.min(100, matchedRate * 100))}%`,
              }}
            />
          </div>
        </div>
      </section>

      <ChartFrame
        title="核心论文引用关系"
        description="箭头从引用论文指向被引论文。节点按连接度优先展示，选择节点可核对论文元数据。"
        action={
          <label className="inline-flex min-h-10 items-center gap-2 rounded-[6px] border border-line bg-surface px-2.5 text-xs text-ink-muted">
            <span>节点上限</span>
            <select
              value={maxNodes}
              onChange={(event) => setMaxNodes(Number(event.target.value))}
              className="min-h-10 min-w-10 bg-transparent text-xs tabular-nums text-ink outline-none"
            >
              <option value={10}>10</option>
              <option value={16}>16</option>
              <option value={24}>24</option>
            </select>
          </label>
        }
        isEmpty={graph.nodes.length === 0}
        emptyTitle="当前结果没有可匹配的引用关系"
        emptyMessage="引用记录可能未匹配到结果集中的论文；未匹配原因仍保留在下方诊断中。"
      >
        <NetworkGraph
          nodes={graph.nodes}
          edges={graph.edges}
          selectedId={selectedId}
          onSelect={(node) => setSelectedId(graphNodeId(node))}
          directed
          ariaLabel="核心论文引用网络"
          labelForNode={(node) =>
            paperIndex.get(graphNodeId(node))?.title ??
            graphNodeLabel(node)
          }
        />
        <CitationNodeDetail
          node={selectedNode}
          paper={selectedPaper}
        />
      </ChartFrame>

      <CitationTable
        edges={result.graphs.citations.edges}
        papers={paperIndex}
      />

      {Object.keys(result.diagnostics.unmatched_citation_reasons).length >
      0 ? (
        <section
          className="workspace-panel px-5 py-5 sm:px-6"
          aria-labelledby="unmatched-citation-heading"
        >
          <h2
            id="unmatched-citation-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            未匹配原因
          </h2>
          <dl className="mt-3 divide-y divide-line text-xs">
            {Object.entries(
              result.diagnostics.unmatched_citation_reasons,
            ).map(([reason, count]) => (
              <div
                key={reason}
                className="flex items-start justify-between gap-4 py-2.5"
              >
                <dt className="break-words leading-5 text-ink-muted">
                  {reason}
                </dt>
                <dd className="shrink-0 tabular-nums text-ink">
                  {formatNumber(count)}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ) : null}
    </div>
  );
}

function CitationMetric({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: string;
  detail: string;
  icon: ReactNode;
}) {
  return (
    <div>
      <dt className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
        <span className="text-citation-strong">{icon}</span>
        {label}
      </dt>
      <dd className="mt-2 text-[26px] font-semibold leading-none tabular-nums tracking-[-0.025em] text-ink">
        {value}
      </dd>
      <dd className="mt-2 text-[11px] text-ink-muted">{detail}</dd>
    </div>
  );
}

function CitationNodeDetail({
  node,
  paper,
}: {
  node: GraphNode | null;
  paper: Paper | null;
}) {
  if (!node) {
    return (
      <p className="mx-3 mt-3 border-t border-line pt-3 text-xs leading-5 text-ink-muted">
        选择一个节点查看论文题名、年份与连接度。
      </p>
    );
  }
  return (
    <div className="mx-3 mt-3 border-t border-line pt-3">
      <h3 className="break-words text-sm font-semibold text-ink">
        {paper?.title ?? graphNodeLabel(node)}
      </h3>
      <p className="mt-1 text-[11px] leading-5 text-ink-muted">
        {paper?.year ?? "年份缺失"} · {paper?.venue ?? "期刊未记录"} · 连接度{" "}
        {formatNumber(Number(node.degree))} · 入度{" "}
        {formatNumber(Number(node.in_degree))} · 出度{" "}
        {formatNumber(Number(node.out_degree))}
      </p>
    </div>
  );
}

export function CitationTable({
  edges,
  papers,
}: {
  edges: GraphEdge[];
  papers: Map<string, Paper>;
}) {
  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="citation-table-heading"
    >
      <div className="border-b border-line px-5 py-4 sm:px-6">
        <h2
          id="citation-table-heading"
          className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
        >
          引用关系表
        </h2>
        <p className="mt-1 text-sm leading-6 text-ink-muted">
          网络图的可访问表格替代，展示全部去重后的有向边。
        </p>
      </div>
      {edges.length === 0 ? (
        <p className="px-5 py-8 text-center text-xs text-ink-muted sm:px-6">
          当前结果没有匹配的引用边。
        </p>
      ) : (
        <>
          <div className="hidden overflow-x-auto lg:block">
            <table className="w-full text-left text-xs">
              <caption className="sr-only">引用论文到被引论文的关系</caption>
              <thead className="border-b border-line bg-surface-strong text-ink-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium sm:px-6">引用论文</th>
                  <th className="px-3 py-2.5 font-medium">被引论文</th>
                  <th className="px-5 py-2.5 text-right font-medium sm:px-6">
                    权重
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {edges.map((edge) => (
                  <tr key={`${edge.source}-${edge.target}`}>
                    <th
                      scope="row"
                      className="max-w-[360px] break-words px-5 py-3 font-medium text-ink sm:px-6"
                    >
                      {paperDisplayTitle(edge.source, papers)}
                    </th>
                    <td className="max-w-[360px] break-words px-3 py-3 text-ink-muted">
                      {paperDisplayTitle(edge.target, papers)}
                    </td>
                    <td className="px-5 py-3 text-right tabular-nums text-ink-muted sm:px-6">
                      {formatNumber(Number(edge.weight ?? 1))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="divide-y divide-line lg:hidden">
            {edges.map((edge) => (
              <li
                key={`${edge.source}-${edge.target}`}
                className="px-5 py-3 text-xs leading-5"
              >
                <p className="break-words font-medium text-ink">
                  {paperDisplayTitle(edge.source, papers)}
                </p>
                <p className="mt-1 break-words text-ink-muted">
                  引用 → 被引：{paperDisplayTitle(edge.target, papers)}
                </p>
                <p className="mt-1 text-[10px] text-ink-faint">
                  权重 {formatNumber(Number(edge.weight ?? 1))}
                </p>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

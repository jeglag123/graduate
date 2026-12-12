import { formatNumber } from "../../lib/format";
import { paperDisplayTitle } from "../../lib/paperMetadata";
import type { GraphEdge, Paper } from "../../types/api";

interface CitationTableProps {
  edges: GraphEdge[];
  papers: Map<string, Paper>;
  totalEdgeCount?: number;
}

export function CitationTable({
  edges,
  papers,
  totalEdgeCount = edges.length,
}: CitationTableProps) {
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
          网络图的可访问表格替代；当前展示 {formatNumber(edges.length)} /{" "}
          {formatNumber(totalEdgeCount)} 条候选有向边。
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
                      {edge.source === edge.target
                        ? "引用自身（自环）"
                        : paperDisplayTitle(edge.target, papers)}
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
                  {edge.source === edge.target
                    ? "引用自身（自环）"
                    : `引用 → 被引：${paperDisplayTitle(edge.target, papers)}`}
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

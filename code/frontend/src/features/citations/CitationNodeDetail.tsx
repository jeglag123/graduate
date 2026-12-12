import { ExternalLink } from "lucide-react";

import { graphNodeLabel } from "../../lib/analysis";
import { formatNumber } from "../../lib/format";
import { doiUrl } from "../../lib/paperMetadata";
import type { GraphNode, Paper } from "../../types/api";

export function CitationNodeDetail({
  node,
  paper,
}: {
  node: GraphNode | null;
  paper: Paper | null;
}) {
  if (!node) {
    return (
      <p className="mx-3 mt-3 border-t border-line pt-3 text-xs leading-5 text-ink-muted">
        选择一个节点查看论文题名、年份、DOI 与连接度。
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
        {formatNumber(Number(node.out_degree))} · 中心性{" "}
        {finiteNumber(node.degree_centrality).toFixed(3)}
      </p>
      {paper?.doi ? (
        <a
          href={doiUrl(paper.doi)}
          target="_blank"
          rel="noreferrer"
          className="mt-2 inline-flex min-h-10 items-center gap-1.5 break-all text-[11px] font-medium text-citation-strong hover:underline"
        >
          DOI {paper.doi}
          <ExternalLink size={12} strokeWidth={1.8} aria-hidden="true" />
        </a>
      ) : (
        <p className="mt-2 text-[10px] text-ink-faint">DOI 未记录</p>
      )}
    </div>
  );
}

function finiteNumber(value: unknown): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

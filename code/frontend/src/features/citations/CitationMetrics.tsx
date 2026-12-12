import type { ReactNode } from "react";
import { CircleSlash2, GitBranch, Network } from "lucide-react";

import { formatNumber, formatPercent } from "../../lib/format";
import type { SearchResult } from "../../types/api";

export function CitationMetrics({ result }: { result: SearchResult }) {
  const coverageDenominator = Math.max(
    1,
    result.summary.candidate_reference_count,
  );
  const matchedRate =
    result.summary.citation_record_count / coverageDenominator;

  return (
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

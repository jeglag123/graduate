import { useEffect, useRef } from "react";
import {
  ArrowRight,
  BookmarkCheck,
  BookmarkPlus,
  CircleAlert,
  GitBranch,
} from "lucide-react";

import { formatNumber, formatPercent } from "../../lib/format";
import {
  buildDirectionPaperScope,
  directionAnchorId,
} from "../../lib/directionScope";
import type { DirectionPaperScope } from "../../lib/directionScope";
import type {
  DirectionKeywordEvidence,
  DirectionRecommendation,
  Paper,
} from "../../types/api";
import { DirectionRelatedPapers } from "./DirectionRelatedPapers";

interface DirectionCardProps {
  direction: DirectionRecommendation;
  paperIndex: Map<string, Paper>;
  onSelectPaper: (paper: Paper) => void;
  onExploreDirection: (scope: DirectionPaperScope) => void;
  todoState?: "available" | "added";
  onToggleTodo?: () => void;
}

const CATEGORY_LABELS: Record<string, string> = {
  emerging: "新兴",
  rising: "上升",
  stable: "稳定",
  declining: "下降",
  insufficient: "数据不足",
};

export function DirectionCard({
  direction,
  paperIndex,
  onSelectPaper,
  onExploreDirection,
  todoState = "available",
  onToggleTodo = () => {},
}: DirectionCardProps) {
  const anchorId = directionAnchorId(direction.direction_id);
  const todoAdded = todoState === "added";
  const detailsRef = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    const openForHash = () => {
      const details = detailsRef.current;
      if (
        !details ||
        !shouldOpenDirectionDetails(
          window.location.hash,
          anchorId,
        )
      ) {
        return;
      }
      details.open = true;
      details.scrollIntoView({
        block: "start",
        behavior: "auto",
      });
    };
    openForHash();
    window.addEventListener("hashchange", openForHash);
    return () => {
      window.removeEventListener("hashchange", openForHash);
    };
  }, [anchorId]);

  return (
    <article
      id={anchorId}
      className="min-w-0 scroll-mt-24 rounded-[7px] border border-line bg-surface p-4"
    >
      <div className="flex items-start justify-between gap-3">
        <span className="rounded-[4px] border border-line bg-surface-strong px-1.5 py-0.5 text-[10px] font-medium text-ink-muted">
          启发式线索
        </span>
        <div className="text-right">
          <p className="text-[10px] text-ink-faint">线索强度</p>
          <p className="mt-0.5 text-lg font-semibold tabular-nums text-ink">
            {formatPercent(direction.confidence)}
          </p>
        </div>
      </div>

      <h3 className="mt-3 break-words text-[15px] font-semibold leading-6 text-ink">
        {direction.title}
      </h3>
      <p className="mt-2 line-clamp-3 break-words text-[11px] leading-5 text-ink-muted">
        {direction.evidence.summary}
      </p>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {direction.keywords.map((keyword) => (
          <span
            key={keyword}
            className="max-w-full break-words rounded-[4px] border border-line bg-surface-strong px-2 py-1 text-[10px] text-ink-muted"
          >
            {keyword}
          </span>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-[10px] leading-5 text-ink-faint">
        <span>{direction.representative_paper_ids.length} 篇代表论文</span>
        <span>{direction.related_papers.length} 篇相关论文</span>
        <span>
          共现 {formatNumber(direction.evidence.cooccurrence_support)} 篇
        </span>
      </div>

      <div className="mt-4 grid gap-2">
        <button
          type="button"
          aria-pressed={todoAdded}
          onClick={onToggleTodo}
          className={[
            "inline-flex min-h-10 w-full items-center justify-center gap-2 rounded-[7px] border px-3 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2",
            todoAdded
              ? "border-accent/20 bg-accent-soft text-accent-strong hover:bg-accent-soft/75"
              : "border-line bg-surface text-ink-muted hover:border-line-strong hover:bg-surface-strong hover:text-ink",
          ].join(" ")}
        >
          {todoAdded ? (
            <BookmarkCheck
              size={14}
              strokeWidth={1.9}
              aria-hidden="true"
            />
          ) : (
            <BookmarkPlus
              size={14}
              strokeWidth={1.9}
              aria-hidden="true"
            />
          )}
          {todoAdded ? "已加入" : "加入待办"}
        </button>
        <button
          type="button"
          onClick={() =>
            onExploreDirection(
              buildDirectionPaperScope(direction),
            )
          }
          className="inline-flex min-h-10 w-full items-center justify-center gap-2 rounded-[7px] bg-accent px-3 text-xs font-semibold text-white transition-colors hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 focus-visible:ring-offset-2"
        >
          筛选到论文
          <ArrowRight size={14} strokeWidth={1.9} aria-hidden="true" />
        </button>
      </div>

      <details
        ref={detailsRef}
        className="mt-3 border-t border-line pt-3"
      >
        <summary className="flex min-h-10 cursor-pointer list-none items-center justify-between gap-2 rounded-[5px] text-xs font-medium text-ink-muted outline-none hover:text-ink focus-visible:ring-2 focus-visible:ring-accent/45">
          查看证据与论文
          <GitBranch
            size={13}
            strokeWidth={1.8}
            aria-hidden="true"
          />
        </summary>

        <div className="mt-2 space-y-4">
          <section aria-labelledby={`${anchorId}-evidence`}>
            <h4
              id={`${anchorId}-evidence`}
              className="text-xs font-semibold text-ink"
            >
              关键词证据
            </h4>
            <dl className="mt-2 divide-y divide-line border-y border-line">
              {direction.evidence.keyword_evidence.map((item) => (
                <KeywordEvidenceRow
                  key={item.term}
                  evidence={item}
                />
              ))}
            </dl>
            <div className="mt-3 grid grid-cols-2 gap-2 text-[10px] leading-4 text-ink-muted">
              <p>
                引用支持{" "}
                <span className="font-semibold tabular-nums text-ink">
                  {formatNumber(direction.evidence.citation_support)}
                </span>
              </p>
              <p>
                代表论文引用边{" "}
                <span className="font-semibold tabular-nums text-ink">
                  {formatNumber(
                    direction.evidence.citation_edge_support,
                  )}
                </span>
              </p>
            </div>
          </section>

          <section className="border-t border-line pt-3">
            <h4 className="text-xs font-semibold text-ink">判断依据</h4>
            <p className="mt-1.5 break-words text-[10px] leading-5 text-ink-muted">
              {direction.reason}
            </p>
          </section>

          {direction.data_gaps.length > 0 ? (
            <section className="border-t border-line pt-3">
              <h4 className="flex items-center gap-1.5 text-xs font-semibold text-ink">
                <CircleAlert
                  size={13}
                  strokeWidth={1.8}
                  className="text-warning"
                  aria-hidden="true"
                />
                数据边界
              </h4>
              <ul className="mt-1.5 space-y-1 text-[10px] leading-5 text-ink-muted">
                {direction.data_gaps.map((gap) => (
                  <li key={gap}>{gap}</li>
                ))}
              </ul>
            </section>
          ) : null}

          <div className="border-t border-line pt-3">
            <DirectionRelatedPapers
              direction={direction}
              paperIndex={paperIndex}
              onSelectPaper={onSelectPaper}
            />
          </div>
        </div>
      </details>
    </article>
  );
}

export function shouldOpenDirectionDetails(
  hash: string,
  anchorId: string,
): boolean {
  return hash === `#${anchorId}`;
}

function KeywordEvidenceRow({
  evidence,
}: {
  evidence: DirectionKeywordEvidence;
}) {
  const frequency = evidence.frequency_by_year
    .map(({ year, count }) => `${year}:${count}`)
    .join(" · ");
  return (
    <div className="py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <dt className="min-w-0 break-words text-xs font-medium text-ink">
          {evidence.term}
        </dt>
        <dd className="text-[10px] text-ink-faint">
          {CATEGORY_LABELS[evidence.trend_category] ??
            evidence.trend_category}
        </dd>
      </div>
      <dd className="mt-1 grid gap-1 text-[10px] leading-4 text-ink-muted">
        <span>频次 {frequency || "未记录"}</span>
        <span>
          中心性 {evidence.degree_centrality.toFixed(3)} · 度数{" "}
          {formatNumber(evidence.degree)} · 引用{" "}
          {formatNumber(evidence.citation_support)}
        </span>
      </dd>
    </div>
  );
}

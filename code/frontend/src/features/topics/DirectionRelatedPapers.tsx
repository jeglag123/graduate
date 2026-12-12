import { ExternalLink, Quote } from "lucide-react";

import { formatNumber } from "../../lib/format";
import { directionAnchorId } from "../../lib/directionScope";
import {
  doiUrl,
  paperCitationContext,
} from "../../lib/paperMetadata";
import { sourceSummary } from "../../lib/paperMetadata";
import type {
  DirectionRecommendation,
  Paper,
  RelatedPaperRecommendation,
} from "../../types/api";

interface DirectionRelatedPapersProps {
  direction: DirectionRecommendation;
  paperIndex: Map<string, Paper>;
  onSelectPaper: (paper: Paper) => void;
}

export function DirectionRelatedPapers({
  direction,
  paperIndex,
  onSelectPaper,
}: DirectionRelatedPapersProps) {
  const anchorId = directionAnchorId(direction.direction_id);
  const representativePapers = direction.representative_paper_ids
    .map((paperId) => paperIndex.get(paperId))
    .filter((paper): paper is Paper => Boolean(paper));

  return (
    <div className="space-y-5">
      <section aria-labelledby={`${anchorId}-representatives`}>
        <h4
          id={`${anchorId}-representatives`}
          className="text-xs font-semibold text-ink"
        >
          代表论文
        </h4>
        {representativePapers.length === 0 ? (
          <p className="mt-2 text-[11px] leading-5 text-ink-muted">
            代表论文未匹配到当前返回的论文集合。
          </p>
        ) : (
          <ul className="mt-2 space-y-2">
            {representativePapers.map((paper) => {
              const context = paperCitationContext(paper, 2);
              return (
                <li key={paper.paper_id}>
                  <button
                    type="button"
                    onClick={() => onSelectPaper(paper)}
                    className="group flex min-h-10 w-full items-start justify-between gap-3 rounded-[5px] py-1 text-left outline-none hover:text-accent-strong focus-visible:ring-2 focus-visible:ring-accent/45"
                  >
                    <span className="min-w-0">
                      <span className="block break-words text-xs font-medium leading-5 text-ink group-hover:text-accent-strong">
                        {paper.title}
                      </span>
                      {context ? (
                        <span className="mt-0.5 block text-[10px] leading-4 text-ink-faint">
                          {context}
                        </span>
                      ) : null}
                    </span>
                    <span className="inline-flex shrink-0 items-center gap-1 text-[10px] tabular-nums text-ink-muted">
                      <Quote
                        size={11}
                        strokeWidth={1.8}
                        aria-hidden="true"
                      />
                      {formatNumber(paper.citation_count)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section
        aria-labelledby={`${anchorId}-related`}
        className="border-t border-line pt-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4
            id={`${anchorId}-related`}
            className="text-xs font-semibold text-ink"
          >
            相关论文
          </h4>
          <span className="text-[10px] tabular-nums text-ink-faint">
            {direction.related_papers.length} 篇
          </span>
        </div>
        <p className="mt-1 text-[10px] leading-4 text-ink-faint">
          {direction.related_paper_note}
        </p>
        {direction.related_papers.length === 0 ? (
          <p className="mt-3 border-l-2 border-line-strong pl-3 text-[11px] leading-5 text-ink-muted">
            没有可解释的相关论文，系统未填充无依据推荐。
          </p>
        ) : (
          <ul className="mt-3 space-y-3">
            {direction.related_papers.map((paper) => (
              <RelatedPaperItem
                key={paper.paper_id}
                recommendation={paper}
                paper={paperIndex.get(paper.paper_id)}
                onSelectPaper={onSelectPaper}
              />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function RelatedPaperItem({
  recommendation,
  paper,
  onSelectPaper,
}: {
  recommendation: RelatedPaperRecommendation;
  paper?: Paper;
  onSelectPaper: (paper: Paper) => void;
}) {
  const title = paper?.title ?? recommendation.title;
  const context = paper
    ? paperCitationContext(paper, 2)
    : [
        recommendation.year === null
          ? null
          : String(recommendation.year),
        recommendation.source.length > 0
          ? sourceSummary(recommendation.source)
          : null,
      ]
        .filter((item): item is string => Boolean(item))
        .join(" · ");

  return (
    <li className="border-l-2 border-citation/35 pl-3">
      <div className="flex items-start justify-between gap-3">
        {paper ? (
          <button
            type="button"
            onClick={() => onSelectPaper(paper)}
            className="min-h-10 min-w-0 text-left text-xs font-medium leading-5 text-ink underline-offset-4 hover:text-accent-strong hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
          >
            {title}
          </button>
        ) : (
          <p className="min-w-0 break-words text-xs font-medium leading-5 text-ink">
            {title}
          </p>
        )}
        <span className="shrink-0 rounded-[4px] bg-citation-soft px-1.5 py-0.5 text-[10px] tabular-nums text-citation-strong">
          匹配 {Math.round(recommendation.score * 100)}%
        </span>
      </div>
      {context ? (
        <p className="mt-1 break-words text-[10px] leading-4 text-ink-faint">
          {context}
        </p>
      ) : null}
      <p className="mt-1 text-[10px] leading-5 text-ink-muted">
        {recommendation.match_reason}
      </p>
      {recommendation.doi ? (
        <a
          href={doiUrl(recommendation.doi)}
          target="_blank"
          rel="noreferrer"
          className="mt-1 inline-flex min-h-10 max-w-full items-center gap-1 break-all text-[10px] leading-4 text-citation-strong underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-citation/45"
          aria-label={`在新窗口打开 DOI：${recommendation.doi}`}
        >
          DOI {recommendation.doi}
          <ExternalLink
            size={11}
            strokeWidth={1.8}
            className="shrink-0"
            aria-hidden="true"
          />
        </a>
      ) : (
        <p className="mt-1 text-[10px] leading-5 text-ink-faint">
          DOI 未收录
        </p>
      )}
    </li>
  );
}

import {
  ArrowRight,
  ExternalLink,
  FileText,
  Quote,
} from "lucide-react";

import { PaginationFooter } from "../../components/ui/PaginationFooter";
import { useVisibleItems } from "../../hooks/useVisibleItems";
import { formatNumber } from "../../lib/format";
import {
  doiUrl,
  paperCitationContext,
  sourceSummary,
} from "../../lib/paperMetadata";
import { sortPapersByCitations } from "../../lib/paperCollection";
import { pageSlice } from "../../lib/pagination";
import type { Paper } from "../../types/api";
import { PaperMetadataBadge } from "./PaperMetadataBadge";

interface CorePaperListProps {
  papers: Paper[];
  limit?: number;
  onSelectPaper: (paper: Paper) => void;
  onViewAll: () => void;
}

export function CorePaperList({
  papers,
  limit = 6,
  onSelectPaper,
  onViewAll,
}: CorePaperListProps) {
  const sorted = sortPapersByCitations(papers);
  const pagination = useVisibleItems(
    sorted.length,
    limit,
    sorted.map((paper) => paper.paper_id).join("|"),
  );
  const visiblePapers = pageSlice(sorted, pagination.visibleCount);

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="core-papers-heading"
    >
      <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-5 sm:px-6">
        <div>
          <h2
            id="core-papers-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            核心论文
          </h2>
          <p className="mt-1 max-w-[62ch] text-sm leading-6 text-ink-muted">
            按当前结果集内的被引次数排序，保留来源与 DOI 以便核查。
          </p>
        </div>
        <span className="shrink-0 rounded-[6px] border border-line bg-surface-strong px-2 py-1 text-[11px] font-medium tabular-nums text-ink-muted">
          {formatNumber(papers.length)} 篇
        </span>
      </div>

      {sorted.length === 0 ? (
        <div className="px-5 py-10 text-center sm:px-6">
          <FileText
            size={22}
            strokeWidth={1.6}
            className="mx-auto text-ink-faint"
            aria-hidden="true"
          />
          <p className="mt-3 text-sm font-medium text-ink">没有可展示的论文</p>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            可以扩大年份范围或提高每源返回上限后重新检索。
          </p>
        </div>
      ) : (
        <ol className="divide-y divide-line">
          {visiblePapers.map((paper, index) => {
            const context = paperCitationContext(paper);
            return (
              <li
                key={paper.paper_id}
                className="grid gap-3 px-5 py-4 transition-colors duration-150 hover:bg-surface-strong/65 sm:grid-cols-[minmax(0,1fr)_auto] sm:px-6"
              >
                <div className="min-w-0">
                  <div className="flex items-start gap-2.5">
                    <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-[5px] bg-surface-strong text-[11px] font-semibold tabular-nums text-ink-muted">
                      {index + 1}
                    </span>
                    <div className="min-w-0">
                      <h3 className="break-words text-sm font-semibold leading-6 text-ink">
                        <button
                          type="button"
                          onClick={() => onSelectPaper(paper)}
                          className="inline-flex min-h-10 items-center text-left underline-offset-4 hover:text-accent hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                        >
                          {paper.title}
                        </button>
                      </h3>
                      {context ? (
                        <p className="mt-1 break-words text-xs leading-5 text-ink-muted">
                          {context}
                        </p>
                      ) : null}
                    </div>
                  </div>
                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5 pl-8">
                    <PaperMetadataBadge paper={paper} />
                    <span className="rounded-[5px] border border-line bg-surface px-1.5 py-0.5 text-[10px] font-medium text-ink-muted">
                      {sourceSummary(paper.source)}
                    </span>
                    {paper.doi ? (
                      <a
                        href={doiUrl(paper.doi)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 py-0.5 text-[10px] font-medium text-citation-strong underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-citation/45"
                        aria-label={`在新窗口打开 DOI：${paper.doi}`}
                      >
                        DOI
                        <ExternalLink
                          size={10}
                          strokeWidth={1.9}
                          aria-hidden="true"
                        />
                      </a>
                    ) : null}
                  </div>
                </div>
                <div className="flex items-center gap-1.5 self-start pl-8 text-xs text-ink-muted sm:pl-0">
                  <Quote size={13} strokeWidth={1.8} aria-hidden="true" />
                  <span className="tabular-nums">
                    {formatNumber(paper.citation_count)} 次被引
                  </span>
                </div>
              </li>
            );
          })}
        </ol>
      )}

      {papers.length > 0 ? (
        <PaginationFooter
          visibleCount={pagination.visibleCount}
          totalCount={papers.length}
          pageSize={limit}
          onShowMore={pagination.showMore}
          moreLabel={`查看更多 ${formatNumber(limit)} 篇`}
        />
      ) : null}

      {papers.length > limit ? (
        <div className="flex flex-col gap-2 border-t border-line bg-surface-strong px-5 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p className="text-xs leading-5 text-ink-muted">
            可在当前结果内继续加载，或进入论文视图使用完整筛选。
          </p>
          <button
            type="button"
            onClick={onViewAll}
            className="inline-flex min-h-10 items-center gap-1 self-start rounded-[5px] text-xs font-medium text-accent-strong hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 sm:self-auto"
          >
            查看全部论文
            <ArrowRight size={13} strokeWidth={2} aria-hidden="true" />
          </button>
        </div>
      ) : null}
    </section>
  );
}

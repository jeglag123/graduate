import {
  useDeferredValue,
  useMemo,
  useState,
} from "react";
import {
  ChevronRight,
  FileSearch,
  Quote,
  RotateCcw,
  Search,
} from "lucide-react";

import { formatNumber } from "../../lib/format";
import { filterAndSortPapers } from "../../lib/paperCollection";
import {
  paperCitationContext,
  sourceSummary,
} from "../../lib/paperMetadata";
import { sourceLabel } from "../../lib/sources";
import type { DirectionPaperScope } from "../../lib/directionScope";
import type { Author, Paper, Venue } from "../../types/api";
import {
  PaperFilters,
  type PaperFilterState,
} from "./PaperFilters";
import { PaperMetadataBadge } from "./PaperMetadataBadge";
import {
  PaperRankings,
  type PaperRankingSelection,
} from "./PaperRankings";

interface PapersViewProps {
  papers: Paper[];
  authors: Author[];
  venues: Venue[];
  onSelectPaper: (paper: Paper) => void;
  scope?: DirectionPaperScope | null;
  onClearScope?: () => void;
}

const INITIAL_FILTERS: PaperFilterState = {
  year: "all",
  source: "all",
  minCitations: "0",
  completeness: "all",
  sort: "citations_desc",
};

export function PapersView({
  papers,
  authors,
  venues,
  onSelectPaper,
  scope = null,
  onClearScope = () => {},
}: PapersViewProps) {
  const [query, setQuery] = useState("");
  const [filters, setFilters] =
    useState<PaperFilterState>(INITIAL_FILTERS);
  const [selectedRanking, setSelectedRanking] =
    useState<PaperRankingSelection | null>(null);
  const deferredQuery = useDeferredValue(query.trim().toLocaleLowerCase());
  const scopePaperIds = useMemo(
    () => new Set(scope?.paperIds ?? []),
    [scope],
  );
  const years = useMemo(
    () =>
      [...new Set(
        papers
          .map((paper) => paper.year)
          .filter(
            (year): year is number =>
              year !== null && Number.isFinite(year),
          ),
      )].sort((left, right) => right - left),
    [papers],
  );
  const sources = useMemo(
    () =>
      [...new Set(papers.flatMap((paper) => paper.source))]
        .filter(Boolean)
        .sort()
        .map((source) => ({
          value: source,
          label: sourceLabel(source),
        })),
    [papers],
  );
  const filtered = useMemo(
    () =>
      filterAndSortPapers(papers, {
        query: deferredQuery,
        year:
          filters.year === "all" ? null : Number(filters.year),
        source: filters.source === "all" ? null : filters.source,
        minCitations: Number(filters.minCitations),
        completeness: filters.completeness,
        sort: filters.sort,
        entityPaperIds: intersectedPaperIds(
          selectedRanking?.rank.paperIds ?? null,
          scope ? scopePaperIds : null,
        ),
      }),
    [
      deferredQuery,
      filters,
      papers,
      scope,
      scopePaperIds,
      selectedRanking,
    ],
  );
  const hasActiveFilters =
    Boolean(query.trim()) ||
    filters.year !== "all" ||
    filters.source !== "all" ||
    filters.minCitations !== "0" ||
    filters.completeness !== "all" ||
    filters.sort !== "citations_desc" ||
    selectedRanking !== null ||
    scope !== null;

  function resetFilters() {
    setQuery("");
    setFilters(INITIAL_FILTERS);
    setSelectedRanking(null);
    onClearScope();
  }

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="papers-view-heading"
    >
      <div className="flex flex-col gap-4 border-b border-line px-5 py-5 sm:flex-row sm:items-end sm:justify-between sm:px-6">
        <div>
          <h2
            id="papers-view-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            论文清单
          </h2>
          <p className="mt-1 max-w-[68ch] text-sm leading-6 text-ink-muted">
            对当前结果集进行核查、筛选和排序，不补充结果之外的数据。
          </p>
        </div>
        <label className="relative block w-full sm:w-[270px]">
          <span className="sr-only">筛选论文</span>
          <Search
            size={15}
            strokeWidth={1.8}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="题名、作者、期刊或关键词"
            className="min-h-10 w-full rounded-[7px] border border-line bg-surface pl-9 pr-3 text-sm text-ink outline-none transition-[border-color,box-shadow] hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </label>
      </div>

      <PaperFilters
        value={filters}
        years={years}
        sources={sources}
        onChange={(patch) =>
          setFilters((current) => ({ ...current, ...patch }))
        }
      />

      <PaperRankings
        papers={papers}
        authors={authors}
        venues={venues}
        selected={selectedRanking}
        onSelect={(selection) => {
          setQuery("");
          setSelectedRanking(selection);
        }}
      />

      {scope ? (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-accent-soft px-5 py-2 sm:px-6">
          <div className="min-w-0">
            <p className="break-words text-[11px] leading-5 text-accent-strong">
              当前方向范围：{scope.label}
            </p>
            <p className="break-words text-[10px] leading-4 text-ink-muted">
              关键词：{scope.keywords.join(" × ")}
            </p>
          </div>
          <button
            type="button"
            onClick={onClearScope}
            className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-accent-strong hover:bg-surface/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
          >
            清除方向范围
          </button>
        </div>
      ) : null}

      {selectedRanking ? (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-accent-soft px-5 py-2 sm:px-6">
          <p className="text-[11px] leading-5 text-accent-strong">
            当前范围：
            {selectedRanking.kind === "author" ? "作者" : "期刊"} ·{" "}
            {selectedRanking.rank.label}
          </p>
          <button
            type="button"
            onClick={() => setSelectedRanking(null)}
            className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-accent-strong hover:bg-surface/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
          >
            清除范围
          </button>
        </div>
      ) : null}

      <div className="flex min-h-10 flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-strong px-5 py-2 text-[11px] text-ink-muted sm:px-6">
        <span aria-live="polite">
          共 {formatNumber(filtered.length)} 篇
          {filtered.length !== papers.length
            ? ` / 当前结果 ${formatNumber(papers.length)} 篇`
            : ""}
        </span>
        <div className="flex items-center gap-2">
          {hasActiveFilters ? (
            <button
              type="button"
              onClick={resetFilters}
              className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-ink-muted hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
            >
              <RotateCcw size={12} strokeWidth={1.9} aria-hidden="true" />
              重置筛选
            </button>
          ) : null}
          <span>点击论文打开详情</span>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="px-5 py-12 text-center sm:px-6">
          <FileSearch
            size={25}
            strokeWidth={1.6}
            className="mx-auto text-ink-faint"
            aria-hidden="true"
          />
          <p className="mt-3 text-sm font-medium text-ink">
            {papers.length === 0 ? "当前结果没有论文" : "没有匹配的论文"}
          </p>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            {papers.length === 0
              ? "可以扩大年份范围或提高每源返回上限后重新检索。"
              : "调整年份、来源、引用数或完整度条件后重试。"}
          </p>
          {papers.length > 0 && hasActiveFilters ? (
            <button
              type="button"
              onClick={resetFilters}
              className="mt-4 inline-flex min-h-10 items-center gap-1 rounded-[7px] border border-line bg-surface px-3 text-xs font-medium text-ink hover:border-line-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
            >
              <RotateCcw size={13} strokeWidth={1.9} aria-hidden="true" />
              清除筛选
            </button>
          ) : null}
        </div>
      ) : (
        <ol className="divide-y divide-line">
          {filtered.map((paper, index) => {
            const context = paperCitationContext(paper);
            return (
              <li key={paper.paper_id}>
                <button
                  type="button"
                  onClick={() => onSelectPaper(paper)}
                  className="group grid w-full gap-3 px-5 py-4 text-left transition-colors duration-150 hover:bg-surface-strong/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent/45 sm:grid-cols-[minmax(0,1fr)_auto] sm:px-6"
                >
                  <span className="min-w-0">
                    <span className="flex items-start gap-2.5">
                      <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-[5px] bg-surface-strong text-[11px] font-semibold tabular-nums text-ink-muted">
                        {index + 1}
                      </span>
                      <span className="min-w-0">
                        <span className="block break-words text-sm font-semibold leading-6 text-ink group-hover:text-accent-strong">
                          {paper.title}
                        </span>
                        {context ? (
                          <span className="mt-1 block break-words text-xs leading-5 text-ink-muted">
                            {context}
                          </span>
                        ) : null}
                        <span className="mt-2 flex flex-wrap items-center gap-1.5">
                          <PaperMetadataBadge paper={paper} />
                          <span className="text-[10px] text-ink-faint">
                            {sourceSummary(paper.source)}
                          </span>
                        </span>
                      </span>
                    </span>
                  </span>
                  <span className="flex items-center justify-between gap-3 pl-8 text-xs text-ink-muted sm:justify-end sm:pl-0">
                    <span className="inline-flex items-center gap-1.5">
                      <Quote
                        size={13}
                        strokeWidth={1.8}
                        aria-hidden="true"
                      />
                      <span className="tabular-nums">
                        {formatNumber(paper.citation_count)} 次被引
                      </span>
                    </span>
                    <ChevronRight
                      size={15}
                      strokeWidth={1.8}
                      className="text-ink-faint transition-transform duration-150 group-hover:translate-x-0.5"
                      aria-hidden="true"
                    />
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}

function intersectedPaperIds(
  rankingIds: string[] | null,
  scopeIds: Set<string> | null,
): string[] | null {
  if (rankingIds === null && scopeIds === null) {
    return null;
  }
  if (rankingIds === null) {
    return scopeIds ? [...scopeIds] : null;
  }
  if (scopeIds === null) {
    return rankingIds;
  }
  return rankingIds.filter((paperId) => scopeIds.has(paperId));
}

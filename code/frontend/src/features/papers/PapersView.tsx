import {
  useDeferredValue,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  FileSearch,
  RotateCcw,
  Search,
} from "lucide-react";

import { PaginationFooter } from "../../components/ui/PaginationFooter";
import { useVisibleItems } from "../../hooks/useVisibleItems";
import { filterAndSortPapers } from "../../lib/paperCollection";
import { pageSlice } from "../../lib/pagination";
import { sourceLabel } from "../../lib/sources";
import {
  directionRelevanceOrder,
  rankDirectionPapers,
  type RankedDirectionPaper,
} from "../../lib/directionRelevance";
import type { DirectionPaperScope } from "../../lib/directionScope";
import type {
  Author,
  DirectionRecommendation,
  GraphTable,
  Paper,
  QuerySummary,
  Venue,
} from "../../types/api";
import {
  PaperFilters,
  type PaperFilterState,
} from "./PaperFilters";
import { PaperListItem } from "./PaperListItem";
import { PaperResultToolbar } from "./PaperResultToolbar";
import { PaperSelectionBanners } from "./PaperSelectionBanners";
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
  direction?: DirectionRecommendation | null;
  query?: QuerySummary;
  keywordGraph?: GraphTable;
  citationGraph?: GraphTable;
}

const INITIAL_FILTERS: PaperFilterState = {
  year: "all",
  source: "all",
  minCitations: "0",
  completeness: "all",
  sort: "citations_desc",
};

const EMPTY_GRAPH: GraphTable = {
  directed: false,
  nodes: [],
  edges: [],
  metadata: {},
};

export function PapersView({
  papers,
  authors,
  venues,
  onSelectPaper,
  scope = null,
  onClearScope = () => {},
  direction = null,
  query = { topic: "", start_year: 0, end_year: 0 },
  keywordGraph = EMPTY_GRAPH,
  citationGraph = EMPTY_GRAPH,
}: PapersViewProps) {
  const [searchText, setSearchText] = useState("");
  const [filters, setFilters] =
    useState<PaperFilterState>(() => filtersForScope(scope));
  const [pageSize, setPageSize] = useState(20);
  const [selectedRanking, setSelectedRanking] =
    useState<PaperRankingSelection | null>(null);

  useEffect(() => {
    setFilters((current) => ({
      ...current,
      sort: scope ? "direction_relevance" : "citations_desc",
    }));
    setSelectedRanking(null);
  }, [scope?.directionId]);

  const deferredQuery = useDeferredValue(
    searchText.trim().toLocaleLowerCase(),
  );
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
  const rankedByDirection = useMemo(() => {
    if (!scope || !direction) {
      return [] as RankedDirectionPaper[];
    }
    return rankDirectionPapers({
      papers,
      scope,
      direction,
      query,
      keywordGraph,
      citationGraph,
    });
  }, [
    citationGraph,
    direction,
    keywordGraph,
    papers,
    query,
    scope,
  ]);
  const relevanceByPaper = useMemo(
    () =>
      new Map(
        rankedByDirection.map((item) => [
          item.paper.paper_id,
          item,
        ]),
      ),
    [rankedByDirection],
  );
  const directionOrder = useMemo(
    () =>
      scope && direction
        ? directionRelevanceOrder(rankedByDirection)
        : null,
    [direction, rankedByDirection, scope],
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
        directionOrder,
      }),
    [
      deferredQuery,
      filters,
      papers,
      directionOrder,
      scope,
      scopePaperIds,
      selectedRanking,
    ],
  );
  const pagination = useVisibleItems(
    filtered.length,
    pageSize,
    [
      deferredQuery,
      filters.year,
      filters.source,
      filters.minCitations,
      filters.completeness,
      filters.sort,
      scope?.directionId ?? "",
      selectedRanking?.rank.id ?? "",
    ].join("|"),
  );
  const visiblePapers = pageSlice(filtered, pagination.visibleCount);
  const hasActiveFilters =
    Boolean(searchText.trim()) ||
    filters.year !== "all" ||
    filters.source !== "all" ||
    filters.minCitations !== "0" ||
    filters.completeness !== "all" ||
    filters.sort !==
      (scope
        ? "direction_relevance"
        : INITIAL_FILTERS.sort) ||
    selectedRanking !== null ||
    scope !== null;

  function resetFilters() {
    setSearchText("");
    setFilters(filtersForScope(scope));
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
            value={searchText}
            onChange={(event) => setSearchText(event.target.value)}
            placeholder="题名、作者、期刊或关键词"
            className="min-h-10 w-full rounded-[7px] border border-line bg-surface pl-9 pr-3 text-sm text-ink outline-none transition-[border-color,box-shadow] hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </label>
      </div>

      <PaperFilters
        value={filters}
        years={years}
        sources={sources}
        directionSortAvailable={Boolean(scope && direction)}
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
          setSearchText("");
          setSelectedRanking(selection);
        }}
      />

      <PaperSelectionBanners
        scope={scope}
        selectedRanking={selectedRanking}
        onClearScope={() => {
          setFilters(filtersForScope(null));
          onClearScope();
        }}
        onClearRanking={() => setSelectedRanking(null)}
      />

      <PaperResultToolbar
        visibleCount={pagination.visibleCount}
        filteredCount={filtered.length}
        totalCount={papers.length}
        hasActiveFilters={hasActiveFilters}
        onReset={resetFilters}
      />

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
        <>
          <ol className="divide-y divide-line">
            {visiblePapers.map((paper, index) => {
              return (
                <PaperListItem
                  key={paper.paper_id}
                  paper={paper}
                  index={index}
                  relevance={relevanceByPaper.get(paper.paper_id)}
                  onSelectPaper={onSelectPaper}
                />
              );
            })}
          </ol>
          <PaginationFooter
            visibleCount={pagination.visibleCount}
            totalCount={filtered.length}
            pageSize={pageSize}
            onShowMore={pagination.showMore}
            pageSizeOptions={[20, 50, 100]}
            onPageSizeChange={setPageSize}
          />
        </>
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

function filtersForScope(
  scope: DirectionPaperScope | null,
): PaperFilterState {
  return {
    ...INITIAL_FILTERS,
    sort: scope ? "direction_relevance" : "citations_desc",
  };
}

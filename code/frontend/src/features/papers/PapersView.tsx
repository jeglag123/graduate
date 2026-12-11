import { useDeferredValue, useState } from "react";
import {
  ChevronRight,
  FileSearch,
  Quote,
  Search,
} from "lucide-react";

import { formatNumber } from "../../lib/format";
import {
  formatAuthors,
  sortPapersByCitations,
  sourceSummary,
} from "../../lib/paper";
import type { Paper } from "../../types/api";

interface PapersViewProps {
  papers: Paper[];
  onSelectPaper: (paper: Paper) => void;
}

export function PapersView({
  papers,
  onSelectPaper,
}: PapersViewProps) {
  const [query, setQuery] = useState("");
  const deferredQuery = useDeferredValue(query.trim().toLocaleLowerCase());
  const sorted = sortPapersByCitations(papers);
  const filtered = deferredQuery
    ? sorted.filter((paper) => searchableText(paper).includes(deferredQuery))
    : sorted;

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
            按当前结果集内被引次数排序。移动端使用卡片，不依赖横向表格。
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
            className="h-10 w-full rounded-[7px] border border-line bg-surface pl-9 pr-3 text-sm text-ink outline-none transition-[border-color,box-shadow] hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </label>
      </div>

      <div className="flex items-center justify-between border-b border-line bg-surface-strong px-5 py-2.5 text-[11px] text-ink-muted sm:px-6">
        <span>共 {formatNumber(filtered.length)} 篇</span>
        <span>点击论文打开详情</span>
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
              : "尝试缩短筛选词，或清空输入查看全部论文。"}
          </p>
        </div>
      ) : (
        <ol className="divide-y divide-line">
          {filtered.map((paper, index) => (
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
                      <span className="mt-1 block break-words text-xs leading-5 text-ink-muted">
                        {formatAuthors(paper.authors)}
                        {paper.venue ? ` · ${paper.venue}` : ""}
                        {paper.year ? ` · ${paper.year}` : ""}
                      </span>
                      <span className="mt-2 block text-[10px] text-ink-faint">
                        {sourceSummary(paper.source)}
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
          ))}
        </ol>
      )}
    </section>
  );
}

function searchableText(paper: Paper): string {
  return [
    paper.title,
    paper.venue ?? "",
    ...paper.authors,
    ...paper.keywords,
  ]
    .join(" ")
    .toLocaleLowerCase();
}

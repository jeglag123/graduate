import { ChevronRight, Quote } from "lucide-react";

import type { RankedDirectionPaper } from "../../lib/directionRelevance";
import { formatNumber } from "../../lib/format";
import {
  paperCitationContext,
  sourceSummary,
} from "../../lib/paperMetadata";
import type { Paper } from "../../types/api";
import { PaperMetadataBadge } from "./PaperMetadataBadge";

interface PaperListItemProps {
  paper: Paper;
  index: number;
  relevance?: RankedDirectionPaper;
  selected: boolean;
  onToggleSelection: (paper: Paper) => void;
  onSelectPaper: (paper: Paper) => void;
}

export function PaperListItem({
  paper,
  index,
  relevance,
  selected,
  onToggleSelection,
  onSelectPaper,
}: PaperListItemProps) {
  const context = paperCitationContext(paper);
  return (
    <li
      className={[
        "flex items-stretch transition-colors",
        selected ? "bg-accent-soft/45" : "bg-surface",
      ].join(" ")}
    >
      <label
        className="grid min-h-10 w-10 shrink-0 cursor-pointer place-items-center border-r border-line/70 hover:bg-surface-strong focus-within:ring-2 focus-within:ring-inset focus-within:ring-accent/45"
        title={`选择论文：${paper.title}`}
      >
        <span className="sr-only">选择论文：{paper.title}</span>
        <input
          type="checkbox"
          checked={selected}
          onChange={() => onToggleSelection(paper)}
          className="h-4 w-4 accent-accent"
        />
      </label>
      <button
        type="button"
        onClick={() => onSelectPaper(paper)}
        className="group grid min-w-0 flex-1 gap-3 px-3 py-4 text-left transition-colors duration-150 hover:bg-surface-strong/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent/45 sm:grid-cols-[minmax(0,1fr)_auto] sm:px-4"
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
              {relevance ? (
                <span className="mt-2 block rounded-[5px] border border-citation/15 bg-citation-soft/70 px-2 py-1.5 text-[10px] leading-4 text-ink-muted">
                  <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="font-semibold tabular-nums text-citation-strong">
                      相对相关度 {relevance.score.toFixed(2)}
                    </span>
                    <span className="break-words">
                      匹配关键词：
                      {relevance.matchedKeywords.length > 0
                        ? relevance.matchedKeywords.join("、")
                        : "方向内代表 / 相邻线索"}
                    </span>
                  </span>
                  <span className="mt-1 block break-words">
                    {relevance.reason}
                  </span>
                </span>
              ) : null}
            </span>
          </span>
        </span>
        <span className="flex items-center justify-between gap-3 pl-8 text-xs text-ink-muted sm:justify-end sm:pl-0">
          <span className="inline-flex items-center gap-1.5">
            <Quote size={13} strokeWidth={1.8} aria-hidden="true" />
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
}

import { useMemo } from "react";
import { Building2, Quote, UsersRound } from "lucide-react";

import { formatNumber } from "../../lib/format";
import {
  buildAuthorRankings,
  buildVenueRankings,
  type PaperRank,
} from "../../lib/paperCollection";
import type { Author, Paper, Venue } from "../../types/api";

export interface PaperRankingSelection {
  kind: "author" | "venue";
  rank: PaperRank;
}

interface PaperRankingsProps {
  papers: Paper[];
  authors: Author[];
  venues: Venue[];
  selected: PaperRankingSelection | null;
  onSelect: (selection: PaperRankingSelection | null) => void;
}

export function PaperRankings({
  papers,
  authors,
  venues,
  selected,
  onSelect,
}: PaperRankingsProps) {
  const authorRanks = useMemo(
    () => buildAuthorRankings(papers, authors),
    [papers, authors],
  );
  const venueRanks = useMemo(
    () => buildVenueRankings(papers, venues),
    [papers, venues],
  );

  return (
    <div className="grid min-w-0 border-b border-line sm:grid-cols-2">
      <RankingList
        title="作者排行"
        icon={<UsersRound size={14} strokeWidth={1.8} aria-hidden="true" />}
        ranks={authorRanks}
        kind="author"
        emptyCopy="当前结果没有可排行的作者。"
        selected={selected}
        onSelect={onSelect}
      />
      <RankingList
        title="期刊排行"
        icon={
          <Building2 size={14} strokeWidth={1.8} aria-hidden="true" />
        }
        ranks={venueRanks}
        kind="venue"
        emptyCopy="当前结果没有可排行的期刊。"
        selected={selected}
        onSelect={onSelect}
        className="border-t border-line sm:border-l sm:border-t-0"
      />
    </div>
  );
}

function RankingList({
  title,
  icon,
  ranks,
  kind,
  emptyCopy,
  selected,
  onSelect,
  className = "",
}: {
  title: string;
  icon: React.ReactNode;
  ranks: PaperRank[];
  kind: PaperRankingSelection["kind"];
  emptyCopy: string;
  selected: PaperRankingSelection | null;
  onSelect: (selection: PaperRankingSelection | null) => void;
  className?: string;
}) {
  return (
    <section className={`min-w-0 px-5 py-4 sm:px-6 ${className}`}>
      <h3 className="flex items-center gap-1.5 text-xs font-semibold text-ink">
        {icon}
        {title}
      </h3>
      {ranks.length === 0 ? (
        <p className="mt-2 text-[11px] leading-5 text-ink-faint">
          {emptyCopy}
        </p>
      ) : (
        <ol className="mt-2 divide-y divide-line">
          {ranks.map((rank, index) => {
            const isSelected =
              selected?.kind === kind && selected.rank.id === rank.id;
            return (
              <li key={rank.id}>
                <button
                  type="button"
                  aria-pressed={isSelected}
                  aria-label={`筛选${kind === "author" ? "作者" : "期刊"}：${rank.label}`}
                  onClick={() =>
                    onSelect(isSelected ? null : { kind, rank })
                  }
                  className={[
                    "group flex min-h-10 w-full min-w-0 items-center gap-2 rounded-[5px] px-1 py-1.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45",
                    isSelected
                      ? "bg-accent-soft text-accent-strong"
                      : "hover:bg-surface-strong",
                  ].join(" ")}
                >
                  <span className="w-5 shrink-0 text-center text-[10px] tabular-nums text-ink-faint">
                    {index + 1}
                  </span>
                  <span className="min-w-0 flex-1 break-words text-xs font-medium leading-5 text-ink group-hover:text-accent-strong">
                    {rank.label}
                    {rank.uncertain && rank.affiliations?.length ? (
                      <span className="mt-0.5 block text-[10px] font-normal leading-4 text-ink-faint">
                        机构：{rank.affiliations.join(" / ")}
                      </span>
                    ) : null}
                  </span>
                  <span className="inline-flex shrink-0 items-center gap-1 text-[10px] tabular-nums text-ink-muted">
                    <Quote size={10} strokeWidth={1.8} aria-hidden="true" />
                    {formatNumber(rank.paperCount)} 篇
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

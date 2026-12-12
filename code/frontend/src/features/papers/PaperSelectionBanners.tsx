import type { DirectionPaperScope } from "../../lib/directionScope";
import type { PaperRankingSelection } from "./PaperRankings";

interface PaperSelectionBannersProps {
  scope: DirectionPaperScope | null;
  selectedRanking: PaperRankingSelection | null;
  onClearScope: () => void;
  onClearRanking: () => void;
}

export function PaperSelectionBanners({
  scope,
  selectedRanking,
  onClearScope,
  onClearRanking,
}: PaperSelectionBannersProps) {
  return (
    <>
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
            onClick={onClearRanking}
            className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-accent-strong hover:bg-surface/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
          >
            清除范围
          </button>
        </div>
      ) : null}
    </>
  );
}

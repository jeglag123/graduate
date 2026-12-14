import {
  useEffect,
  useState,
  type RefObject,
} from "react";

import { PaginationFooter } from "../../components/ui/PaginationFooter";
import type { RankedDirectionPaper } from "../../lib/directionRelevance";
import {
  clearPaperSelection,
  createPaperSelection,
  deselectVisiblePapers,
  paperIdsForJob,
  selectVisiblePapers,
  togglePaperSelection,
} from "../../lib/paperSelection";
import type { Paper } from "../../types/api";
import { PaperListItem } from "./PaperListItem";
import { PaperSelectionToolbar } from "./PaperSelectionToolbar";

interface PaperResultsListProps {
  jobId: string;
  papers: readonly Paper[];
  visiblePapers: readonly Paper[];
  totalCount: number;
  pageSize: number;
  visibleCount: number;
  onShowMore: () => void;
  onPageSizeChange: (value: number) => void;
  relevanceByPaper: ReadonlyMap<string, RankedDirectionPaper>;
  autoLoad: "observer" | "manual";
  sentinelRef: RefObject<HTMLDivElement | null>;
  onSelectPaper: (paper: Paper) => void;
}

export function PaperResultsList({
  jobId,
  papers,
  visiblePapers,
  totalCount,
  pageSize,
  visibleCount,
  onShowMore,
  onPageSizeChange,
  relevanceByPaper,
  autoLoad,
  sentinelRef,
  onSelectPaper,
}: PaperResultsListProps) {
  const [selection, setSelection] = useState(() =>
    createPaperSelection(jobId),
  );

  useEffect(() => {
    setSelection(createPaperSelection(jobId));
  }, [jobId]);

  const selectedIds = paperIdsForJob(selection, jobId);
  const visiblePaperIds = visiblePapers.map(
    (paper) => paper.paper_id,
  );
  const allVisibleSelected =
    visiblePaperIds.length > 0 &&
    visiblePaperIds.every((paperId) => selectedIds.has(paperId));
  const someVisibleSelected = visiblePaperIds.some((paperId) =>
    selectedIds.has(paperId),
  );

  return (
    <>
      <PaperSelectionToolbar
        jobId={jobId}
        papers={papers}
        selectedIds={selectedIds}
        visibleCount={visiblePaperIds.length}
        allVisibleSelected={allVisibleSelected}
        someVisibleSelected={someVisibleSelected}
        onToggleVisible={() => {
          setSelection((current) =>
            allVisibleSelected
              ? deselectVisiblePapers(
                  current,
                  jobId,
                  visiblePaperIds,
                )
              : selectVisiblePapers(
                  current,
                  jobId,
                  visiblePaperIds,
                ),
          );
        }}
        onClear={() =>
          setSelection((current) =>
            clearPaperSelection(current, jobId),
          )
        }
      />
      <ol className="divide-y divide-line" data-paper-list>
        {visiblePapers.map((paper, index) => (
          <PaperListItem
            key={paper.paper_id}
            paper={paper}
            index={index}
            selected={selectedIds.has(paper.paper_id)}
            relevance={relevanceByPaper.get(paper.paper_id)}
            onToggleSelection={(selectedPaper) =>
              setSelection((current) =>
                togglePaperSelection(
                  current,
                  jobId,
                  selectedPaper.paper_id,
                ),
              )
            }
            onSelectPaper={onSelectPaper}
          />
        ))}
      </ol>
      <PaginationFooter
        visibleCount={visibleCount}
        totalCount={totalCount}
        pageSize={pageSize}
        onShowMore={onShowMore}
        pageSizeOptions={[20, 50, 100]}
        onPageSizeChange={onPageSizeChange}
        autoLoad={{ mode: autoLoad, sentinelRef }}
      />
    </>
  );
}

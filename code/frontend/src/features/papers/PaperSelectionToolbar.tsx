import {
  useEffect,
  useRef,
  useState,
} from "react";
import {
  Download,
  Trash2,
  TriangleAlert,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { buildBibTeX } from "../../lib/bibtex";
import { formatNumber } from "../../lib/format";
import type { Paper } from "../../types/api";

interface PaperSelectionToolbarProps {
  jobId: string;
  papers: readonly Paper[];
  selectedIds: ReadonlySet<string>;
  visibleCount: number;
  allVisibleSelected: boolean;
  someVisibleSelected: boolean;
  onToggleVisible: () => void;
  onClear: () => void;
}

export function PaperSelectionToolbar({
  jobId,
  papers,
  selectedIds,
  visibleCount,
  allVisibleSelected,
  someVisibleSelected,
  onToggleVisible,
  onClear,
}: PaperSelectionToolbarProps) {
  const checkboxRef = useRef<HTMLInputElement>(null);
  const [downloadError, setDownloadError] = useState<string | null>(
    null,
  );
  const selectedCount = selectedIds.size;
  const emptySelection = selectedCount === 0;

  useEffect(() => {
    if (checkboxRef.current) {
      checkboxRef.current.indeterminate =
        someVisibleSelected && !allVisibleSelected;
    }
  }, [allVisibleSelected, someVisibleSelected]);

  function handleExport() {
    const selectedPapers = papers.filter((paper) =>
      selectedIds.has(paper.paper_id),
    );
    const content = buildBibTeX(selectedPapers);
    if (!content) {
      setDownloadError("尚未选择可导出的论文。");
      return;
    }
    setDownloadError(null);
    const blob = new Blob([content], {
      type: "application/x-bibtex;charset=utf-8",
    });
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = `wenmai-selected-${jobId}.bib`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(objectUrl);
  }

  return (
    <div className="border-b border-line bg-surface px-5 py-3 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <label className="inline-flex min-h-10 items-center gap-2 rounded-[6px] border border-line bg-surface-strong px-3 text-[11px] font-medium text-ink-muted">
            <input
              ref={checkboxRef}
              type="checkbox"
              checked={allVisibleSelected}
              disabled={visibleCount === 0}
              onChange={onToggleVisible}
              className="h-4 w-4 accent-accent"
              aria-label="选择本页可见论文"
              aria-describedby="paper-selection-help"
            />
            本页可见
          </label>
          <span
            className="text-[11px] tabular-nums text-ink-muted"
            aria-live="polite"
          >
            已选择 {formatNumber(selectedCount)} 篇
          </span>
          <button
            type="button"
            onClick={onClear}
            disabled={emptySelection}
            className="inline-flex min-h-10 items-center gap-1 rounded-[5px] px-2 text-[11px] font-medium text-ink-muted hover:bg-surface-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45 disabled:cursor-not-allowed disabled:text-ink-faint"
          >
            <Trash2 size={12} strokeWidth={1.9} aria-hidden="true" />
            清空选择
          </button>
        </div>
        <Button
          size="sm"
          variant="secondary"
          onClick={handleExport}
          disabled={emptySelection}
          leadingIcon={
            <Download size={14} strokeWidth={1.9} aria-hidden="true" />
          }
          title={
            emptySelection
              ? "请先选择至少一篇论文"
              : `导出 ${selectedCount} 篇论文的 BibTeX`
          }
          aria-describedby="paper-selection-help"
        >
          导出 BibTeX
        </Button>
      </div>
      <p
        id="paper-selection-help"
        className="mt-2 flex items-start gap-1.5 text-[10px] leading-4 text-ink-faint"
      >
        {downloadError ? (
          <TriangleAlert
            size={12}
            strokeWidth={1.8}
            className="mt-0.5 shrink-0 text-danger"
            aria-hidden="true"
          />
        ) : null}
        {downloadError ??
          (emptySelection
            ? "请勾选单篇论文或选择本页可见论文后再导出。"
            : "BibTeX 只写入当前结果中真实存在的字段。")}
      </p>
    </div>
  );
}

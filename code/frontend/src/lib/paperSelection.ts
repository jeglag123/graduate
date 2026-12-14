export interface PaperSelectionState {
  jobId: string;
  paperIds: ReadonlySet<string>;
}

const EMPTY_PAPER_IDS: ReadonlySet<string> = new Set();

export function createPaperSelection(
  jobId: string,
): PaperSelectionState {
  return { jobId, paperIds: new Set() };
}

export function paperIdsForJob(
  state: PaperSelectionState,
  jobId: string,
): ReadonlySet<string> {
  return state.jobId === jobId ? state.paperIds : EMPTY_PAPER_IDS;
}

export function togglePaperSelection(
  state: PaperSelectionState,
  jobId: string,
  paperId: string,
): PaperSelectionState {
  const selected = new Set(paperIdsForJob(state, jobId));
  if (selected.has(paperId)) {
    selected.delete(paperId);
  } else {
    selected.add(paperId);
  }
  return { jobId, paperIds: selected };
}

export function selectVisiblePapers(
  state: PaperSelectionState,
  jobId: string,
  paperIds: readonly string[],
): PaperSelectionState {
  const selected = new Set(paperIdsForJob(state, jobId));
  for (const paperId of paperIds) {
    selected.add(paperId);
  }
  return { jobId, paperIds: selected };
}

export function deselectVisiblePapers(
  state: PaperSelectionState,
  jobId: string,
  paperIds: readonly string[],
): PaperSelectionState {
  const selected = new Set(paperIdsForJob(state, jobId));
  for (const paperId of paperIds) {
    selected.delete(paperId);
  }
  return { jobId, paperIds: selected };
}

export function clearPaperSelection(
  _state: PaperSelectionState,
  jobId: string,
): PaperSelectionState {
  return { jobId, paperIds: new Set() };
}

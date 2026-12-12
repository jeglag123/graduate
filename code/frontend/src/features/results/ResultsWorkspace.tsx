import {
  lazy,
  Suspense,
  useCallback,
  useState,
} from "react";

import type {
  AnalysisViewId,
  JobResponse,
  Paper,
  SearchResult,
} from "../../types/api";
import type { DirectionPaperScope } from "../../lib/directionScope";
import { ResultsOverview } from "../overview/ResultsOverview";
import { AnalysisDiagnostics } from "./AnalysisDiagnostics";
import { ResultViewTabs } from "./ResultViewTabs";
import { ResultsHeader } from "./ResultsHeader";

const TrendsView = lazy(() =>
  import("../trends/TrendsView").then((module) => ({
    default: module.TrendsView,
  })),
);
const KeywordsView = lazy(() =>
  import("../keywords/KeywordsView").then((module) => ({
    default: module.KeywordsView,
  })),
);
const CitationsView = lazy(() =>
  import("../citations/CitationsView").then((module) => ({
    default: module.CitationsView,
  })),
);
const TopicsView = lazy(() =>
  import("../topics/TopicsView").then((module) => ({
    default: module.TopicsView,
  })),
);
const PapersView = lazy(() =>
  import("../papers/PapersView").then((module) => ({
    default: module.PapersView,
  })),
);
const PaperDetailDrawer = lazy(() =>
  import("../papers/PaperDetailDrawer").then((module) => ({
    default: module.PaperDetailDrawer,
  })),
);

interface ResultsWorkspaceProps {
  result: SearchResult;
  job: JobResponse;
  activeView: AnalysisViewId;
  onViewChange: (view: AnalysisViewId) => void;
  onNewSearch: () => void;
  onRetryFailed: () => unknown | Promise<unknown>;
}

export function ResultsWorkspace({
  result,
  job,
  activeView,
  onViewChange,
  onNewSearch,
  onRetryFailed,
}: ResultsWorkspaceProps) {
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [directionScope, setDirectionScope] =
    useState<DirectionPaperScope | null>(null);
  const closePaper = useCallback(() => setSelectedPaper(null), []);
  const exploreDirection = useCallback(
    (scope: DirectionPaperScope) => {
      setSelectedPaper(null);
      setDirectionScope(scope);
      onViewChange("papers");
    },
    [onViewChange],
  );

  return (
    <div className="space-y-5">
      <ResultsHeader
        result={result}
        job={job}
        activeView={activeView}
        onNewSearch={onNewSearch}
        onRetryFailed={onRetryFailed}
      />
      <AnalysisDiagnostics result={result} />
      <ResultViewTabs
        activeView={activeView}
        onChange={(view) => {
          setSelectedPaper(null);
          onViewChange(view);
        }}
      />
      <div
        id={`result-panel-${activeView}`}
        role="tabpanel"
        aria-labelledby={`result-tab-${activeView}`}
        tabIndex={0}
        className="min-w-0 outline-none focus-visible:ring-2 focus-visible:ring-accent/35 focus-visible:ring-offset-4 focus-visible:ring-offset-canvas"
      >
        <Suspense fallback={<ViewLoading />}>
          {activeView === "overview" ? (
            <ResultsOverview
              result={result}
              onSelectView={onViewChange}
              onSelectPaper={setSelectedPaper}
            />
          ) : null}
          {activeView === "trends" ? (
            <TrendsView result={result} jobId={result.job_id} />
          ) : null}
          {activeView === "keywords" ? (
            <KeywordsView result={result} jobId={result.job_id} />
          ) : null}
          {activeView === "citations" ? (
            <CitationsView result={result} jobId={result.job_id} />
          ) : null}
          {activeView === "topics" ? (
            <TopicsView
              result={result}
              jobId={result.job_id}
              onSelectPaper={setSelectedPaper}
              onExploreDirection={exploreDirection}
            />
          ) : null}
          {activeView === "papers" ? (
            <PapersView
              papers={result.papers}
              authors={result.authors}
              venues={result.venues}
              onSelectPaper={setSelectedPaper}
              scope={directionScope}
              onClearScope={() => setDirectionScope(null)}
            />
          ) : null}
        </Suspense>
      </div>
      <Suspense fallback={null}>
        <PaperDetailDrawer paper={selectedPaper} onClose={closePaper} />
      </Suspense>
    </div>
  );
}

function ViewLoading() {
  return (
    <div
      className="workspace-panel space-y-3 px-5 py-8 sm:px-6"
      role="status"
      aria-live="polite"
    >
      <p className="text-sm font-medium text-ink">正在准备分析视图…</p>
      <div className="skeleton-block h-3 w-2/3 rounded-[3px]" />
      <div className="skeleton-block h-3 w-1/2 rounded-[3px]" />
    </div>
  );
}

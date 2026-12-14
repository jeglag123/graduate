import {
  useEffect,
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
import { buildDirectionPaperScope } from "../../lib/directionScope";
import type { DirectionTodo } from "../../lib/directionTodos";
import {
  clearDirectionScopeInUrl,
  directionIdForJobFromUrl,
  setDirectionScopeInUrl,
} from "../../lib/urlState";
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
  directionTodos?: readonly DirectionTodo[];
  onAddDirectionTodo?: (todo: DirectionTodo) => void;
  onRemoveDirectionTodo?: (id: string) => void;
}

export function ResultsWorkspace({
  result,
  job,
  activeView,
  onViewChange,
  onNewSearch,
  onRetryFailed,
  directionTodos = [],
  onAddDirectionTodo = () => {},
  onRemoveDirectionTodo = () => {},
}: ResultsWorkspaceProps) {
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [directionScope, setDirectionScope] =
    useState<DirectionPaperScope | null>(() =>
      directionScopeFromUrl(result),
    );
  useEffect(() => {
    setSelectedPaper(null);
    setDirectionScope(directionScopeFromUrl(result));
  }, [result.job_id]);
  const closePaper = useCallback(() => setSelectedPaper(null), []);
  const exploreDirection = useCallback(
    (scope: DirectionPaperScope) => {
      setSelectedPaper(null);
      setDirectionScope(scope);
      if (typeof window !== "undefined") {
        window.history.replaceState(
          null,
          "",
          setDirectionScopeInUrl(
            window.location.href,
            scope.directionId,
          ),
        );
      }
      onViewChange("papers");
    },
    [onViewChange],
  );
  const clearDirectionScope = useCallback(() => {
    setDirectionScope(null);
    if (typeof window !== "undefined") {
      window.history.replaceState(
        null,
        "",
        clearDirectionScopeInUrl(window.location.href),
      );
    }
  }, []);
  const scopedDirection =
    result.direction_recommendations?.find(
      (direction) =>
        direction.direction_id === directionScope?.directionId,
    ) ?? null;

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
              directionTodos={directionTodos}
              onAddDirectionTodo={onAddDirectionTodo}
              onRemoveDirectionTodo={onRemoveDirectionTodo}
            />
          ) : null}
          {activeView === "papers" ? (
            <PapersView
              jobId={result.job_id}
              papers={result.papers}
              authors={result.authors}
              venues={result.venues}
              onSelectPaper={setSelectedPaper}
              scope={directionScope}
              direction={scopedDirection}
              query={result.query}
              keywordGraph={result.graphs.keywords}
              citationGraph={result.graphs.citations}
              onClearScope={clearDirectionScope}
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

function directionScopeFromUrl(
  result: SearchResult,
): DirectionPaperScope | null {
  if (typeof window === "undefined") {
    return null;
  }
  const directionId = directionIdForJobFromUrl(
    window.location.href,
    result.job_id,
  );
  const direction = result.direction_recommendations?.find(
    (item) => item.direction_id === directionId,
  );
  return direction ? buildDirectionPaperScope(direction) : null;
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

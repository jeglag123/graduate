import { useState } from "react";
import {
  DatabaseBackup,
  FlaskConical,
  LoaderCircle,
  ShieldCheck,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { PullToRefresh } from "../../components/ui/PullToRefresh";
import { WorkspaceErrorPanel } from "../../components/feedback/WorkspaceErrorPanel";
import type { WorkspaceController } from "../../hooks/useWorkspace";
import { useCapabilities } from "../../hooks/useCapabilities";
import {
  clearRecentSearches,
  loadRecentSearches,
  recentSearchToDraft,
  rememberSearch,
} from "../../lib/storage";
import type { DirectionTodo } from "../../lib/directionTodos";
import {
  isActiveJobStatus,
  sourceHealthRows,
} from "../../lib/jobState";
import { syncWorkspaceUrl } from "../../lib/urlState";
import type {
  AnalysisViewId,
  RecentSearch,
  SearchDraft,
  SearchRequestPayload,
} from "../../types/api";
import { JobProgress } from "../jobs/JobProgress";
import { ResultsSkeleton } from "../overview/ResultsSkeleton";
import { ResultsWorkspace } from "../results/ResultsWorkspace";
import { RecentQueries } from "../search/RecentQueries";
import { SearchForm } from "../search/SearchForm";
import { createDefaultSearchDraft } from "../search/searchDefaults";
import { SourceHealth } from "../search/SourceHealth";

interface WorkspacePageProps {
  workspace: WorkspaceController;
  activeView: AnalysisViewId;
  onViewChange: (view: AnalysisViewId) => void;
  directionTodos?: readonly DirectionTodo[];
  onAddDirectionTodo?: (todo: DirectionTodo) => void;
  onRemoveDirectionTodo?: (id: string) => void;
}

export function WorkspacePage({
  workspace,
  activeView,
  onViewChange,
  directionTodos = [],
  onAddDirectionTodo = () => {},
  onRemoveDirectionTodo = () => {},
}: WorkspacePageProps) {
  const [draft, setDraft] = useState<SearchDraft>(() =>
    createDefaultSearchDraft(),
  );
  const [recent, setRecent] = useState<RecentSearch[]>(() =>
    loadRecentSearches(),
  );
  const capabilities = useCapabilities();

  const jobIsActive = workspace.job
    ? isActiveJobStatus(workspace.job.status)
    : false;
  const hasResult = Boolean(workspace.result);
  const sourceRows = sourceHealthRows(workspace.job, workspace.result);
  const mergedRetrySources = Boolean(
    workspace.result && workspace.job?.retry_sources?.length,
  );
  const showPollingError =
    workspace.error?.code === "poll_failed" && jobIsActive;

  async function handleSubmit(payload: SearchRequestPayload) {
    onViewChange("overview");
    const created = await workspace.submitSearch(payload);
    if (created) {
      setRecent(rememberSearch(draft, created.job_id));
    }
  }

  async function handleDemo() {
    onViewChange("overview");
    await workspace.startDemo();
  }

  async function handleRecentSelect(entry: RecentSearch) {
    onViewChange("overview");
    setDraft(recentSearchToDraft(entry));
    if (entry.jobId) {
      const restored = await workspace.restoreJob(entry.jobId);
      if (restored) {
        return;
      }
    } else {
      await workspace.startNewSearch();
    }
    window.setTimeout(() => {
      document
        .querySelector<HTMLInputElement>('input[name="topic"]')
        ?.focus();
    }, 0);
  }

  function handleClearRecent() {
    clearRecentSearches();
    setRecent([]);
  }

  async function handleNewSearch() {
    await workspace.startNewSearch();
    syncWorkspaceUrl(null, "overview");
    onViewChange("overview");
    window.scrollTo({ top: 0, behavior: "smooth" });
    window.setTimeout(() => {
      document
        .querySelector<HTMLInputElement>('input[name="topic"]')
        ?.focus();
    }, 0);
  }

  function handleErrorRetry() {
    workspace.retryError();
  }

  return (
    <div className="workspace-layout min-w-0">
      <p className="sr-only" role="status" aria-live="polite">
        {workspace.result
          ? `${
              workspace.job?.status === "partial"
                ? "部分来源完成"
                : "检索完成"
            }，已加载 ${workspace.result.summary.deduplicated_count} 篇去重论文。`
          : ""}
      </p>
      <div className="min-w-0 space-y-5">
        {!jobIsActive && !hasResult && !workspace.isResultLoading ? (
          <header className="max-w-[76ch]">
            <h1 className="text-[30px] font-semibold leading-[1.12] tracking-[-0.035em] text-ink sm:text-[38px]">
              检索研究方向
            </h1>
            <p className="mt-3 max-w-[66ch] text-sm leading-6 text-ink-muted sm:text-[15px]">
              把分散在 Crossref、OpenAlex 和 arXiv
              的论文整理成一组可核查的研究脉络。
            </p>
          </header>
        ) : null}

        {workspace.error ? (
          <WorkspaceErrorPanel
            error={workspace.error}
            onRetry={
              workspace.error.retryAction || showPollingError
                ? handleErrorRetry
                : undefined
            }
            onDismiss={
              workspace.error.retryAction || showPollingError
                ? undefined
                : workspace.clearError
            }
          />
        ) : null}

        {jobIsActive && workspace.job ? (
          <JobProgress
            job={workspace.job}
            isCancelling={workspace.isCancelling}
            pollNotice={workspace.pollNotice}
            onCancel={() => void workspace.cancelCurrentJob()}
          />
        ) : null}

        {!jobIsActive && workspace.isResultLoading ? (
          <ResultsSkeleton />
        ) : null}

        {!jobIsActive &&
        !workspace.isResultLoading &&
        workspace.result &&
        workspace.job ? (
          <PullToRefresh onRefresh={workspace.refreshResult}>
            <ResultsWorkspace
              key={workspace.result.job_id}
              result={workspace.result}
              job={workspace.job}
              activeView={activeView}
              onViewChange={onViewChange}
              onNewSearch={handleNewSearch}
              onRetryFailed={workspace.retryFailedSources}
              directionTodos={directionTodos}
              onAddDirectionTodo={onAddDirectionTodo}
              onRemoveDirectionTodo={onRemoveDirectionTodo}
            />
          </PullToRefresh>
        ) : null}

        {!jobIsActive &&
        !workspace.isResultLoading &&
        !workspace.result &&
        !workspace.recoveryJobId &&
        !workspace.error?.retryAction ? (
          <SearchForm
            value={draft}
            onChange={setDraft}
            onSubmit={handleSubmit}
            isSubmitting={workspace.isStarting}
            serverFieldErrors={workspace.error?.fieldErrors}
          />
        ) : null}
      </div>

      <aside className="workspace-side min-w-0 space-y-5">
        <SourceHealth
          selectedSources={draft.sources}
          progress={sourceRows}
          jobId={workspace.job?.job_id}
          topic={workspace.job?.topic}
          isDemo={workspace.job?.is_demo}
          capabilities={capabilities}
          retriedSources={workspace.job?.retry_sources}
          sourceScope={mergedRetrySources ? "merged" : "current"}
        />

        <section
          className="workspace-side-section"
          aria-labelledby="demo-heading"
        >
          <div className="flex items-start gap-2.5">
            <span className="grid h-8 w-8 shrink-0 place-items-center rounded-[6px] border border-citation/20 bg-citation-soft text-citation-strong">
              <DatabaseBackup
                size={16}
                strokeWidth={1.8}
                aria-hidden="true"
              />
            </span>
            <div>
              <h2
                id="demo-heading"
                className="text-sm font-semibold text-ink"
              >
                离线演示
              </h2>
              <p className="mt-1 text-xs leading-5 text-ink-muted">
                使用仓库内 fixture 完成去重、趋势、图谱与选题分析，不访问外部学术 API。
              </p>
            </div>
          </div>
          <Button
            variant="secondary"
            className="mt-4 w-full"
            onClick={() => void handleDemo()}
            disabled={workspace.isStarting || jobIsActive}
            leadingIcon={
              workspace.isStarting ? (
                <LoaderCircle
                  className="animate-spin"
                  size={15}
                  strokeWidth={2}
                  aria-hidden="true"
                />
              ) : (
                <FlaskConical
                  size={15}
                  strokeWidth={1.8}
                  aria-hidden="true"
                />
              )
            }
          >
            {workspace.isStarting ? "正在载入" : "打开离线演示"}
          </Button>
          <p className="mt-3 flex items-start gap-1.5 text-[11px] leading-5 text-ink-faint">
            <ShieldCheck
              size={13}
              strokeWidth={1.8}
              className="mt-0.5 shrink-0"
              aria-hidden="true"
            />
            应用可启动时始终可用；外部 API 断开也能完成演示。
          </p>
        </section>

        <RecentQueries
          entries={recent}
          onSelect={handleRecentSelect}
          onClear={handleClearRecent}
        />
      </aside>
    </div>
  );
}

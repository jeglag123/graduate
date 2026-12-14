import { useCallback, useEffect, useState } from "react";

import { AppShell } from "./components/layout/AppShell";
import { MobileDiagnosticsPage } from "./features/mobile/MobileDiagnosticsPage";
import { DirectionTodoPanel } from "./features/todos/DirectionTodoPanel";
import { WorkspacePage } from "./features/workspace/WorkspacePage";
import { useDirectionTodoAvailability } from "./hooks/useDirectionTodoAvailability";
import { useDirectionTodos } from "./hooks/useDirectionTodos";
import { useServiceHealth } from "./hooks/useServiceHealth";
import { useWorkspace } from "./hooks/useWorkspace";
import {
  analysisViewFromUrl,
  clearDirectionScopeInUrl,
  shouldPreserveRestoredWorkspaceUrl,
  syncWorkspaceUrl,
} from "./lib/urlState";
import { isMobileDiagnosticsPath } from "./lib/mobileDiagnostics";
import type { AnalysisViewId } from "./types/api";

export default function App() {
  const pathname =
    typeof window === "undefined" ? "/" : window.location.pathname;
  if (isMobileDiagnosticsPath(pathname)) {
    return <MobileDiagnosticsPage />;
  }
  return <WorkspaceApp />;
}

function WorkspaceApp() {
  const health = useServiceHealth();
  const workspace = useWorkspace();
  const directionTodos = useDirectionTodos();
  const [todoPanelOpen, setTodoPanelOpen] = useState(false);
  const todoAvailability = useDirectionTodoAvailability(
    directionTodos.todos.map((todo) => todo.jobId),
    todoPanelOpen,
  );
  const [activeView, setActiveView] = useState<AnalysisViewId>(() =>
    typeof window === "undefined"
      ? "overview"
      : analysisViewFromUrl(window.location.href),
  );
  const closeTodoPanel = useCallback(
    () => setTodoPanelOpen(false),
    [],
  );
  const goToDirections = useCallback(() => {
    setTodoPanelOpen(false);
    if (workspace.result) {
      setActiveView("topics");
      window.setTimeout(() => {
        window.scrollTo({ top: 0, behavior: "smooth" });
      }, 0);
      return;
    }
    window.setTimeout(() => {
      window.scrollTo({ top: 0, behavior: "smooth" });
      document
        .querySelector<HTMLInputElement>('input[name="topic"]')
        ?.focus();
    }, 0);
  }, [workspace.result]);

  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      shouldPreserveRestoredWorkspaceUrl(
        window.location.href,
        workspace.recoveryJobId,
      )
    ) {
      return;
    }
    syncWorkspaceUrl(workspace.job?.job_id ?? null, activeView);
  }, [
    activeView,
    workspace.job?.job_id,
    workspace.recoveryJobId,
  ]);

  async function startNewSearch() {
    await workspace.startNewSearch();
    setActiveView("overview");
    if (typeof window !== "undefined") {
      window.history.replaceState(
        null,
        "",
        clearDirectionScopeInUrl(window.location.href),
      );
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
    window.setTimeout(() => {
      document
        .querySelector<HTMLInputElement>('input[name="topic"]')
        ?.focus();
    }, 0);
  }

  return (
    <>
      <AppShell
        health={health}
        activeView={activeView}
        analysisAvailable={Boolean(workspace.result)}
        onSelectView={setActiveView}
        onNewSearch={startNewSearch}
        todoCount={directionTodos.todos.length}
        onOpenTodos={() => setTodoPanelOpen(true)}
      >
        <WorkspacePage
          workspace={workspace}
          activeView={activeView}
          onViewChange={setActiveView}
          directionTodos={directionTodos.todos}
          onAddDirectionTodo={directionTodos.addTodo}
          onRemoveDirectionTodo={directionTodos.removeTodo}
        />
      </AppShell>
      {todoPanelOpen ? (
        <DirectionTodoPanel
          todos={directionTodos.todos}
          availabilityByJobId={todoAvailability.availabilityByJobId}
          storageNotice={directionTodos.storageNotice}
          onClose={closeTodoPanel}
          onRemove={directionTodos.removeTodo}
          onRestore={directionTodos.restoreTodo}
          onClear={directionTodos.clearTodos}
          onStatusChange={directionTodos.changeStatus}
          onGoToDirections={goToDirections}
          onRetryAvailability={todoAvailability.retry}
        />
      ) : null}
    </>
  );
}

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "./components/layout/AppShell";
import { DirectionTodoPanel } from "./features/todos/DirectionTodoPanel";
import { WorkspacePage } from "./features/workspace/WorkspacePage";
import { useDirectionTodos } from "./hooks/useDirectionTodos";
import { useServiceHealth } from "./hooks/useServiceHealth";
import { useWorkspace } from "./hooks/useWorkspace";
import {
  analysisViewFromUrl,
  clearDirectionScopeInUrl,
  shouldPreserveRestoredWorkspaceUrl,
  syncWorkspaceUrl,
} from "./lib/urlState";
import type { AnalysisViewId } from "./types/api";

export default function App() {
  const health = useServiceHealth();
  const workspace = useWorkspace();
  const directionTodos = useDirectionTodos();
  const [todoPanelOpen, setTodoPanelOpen] = useState(false);
  const [activeView, setActiveView] = useState<AnalysisViewId>(() =>
    typeof window === "undefined"
      ? "overview"
      : analysisViewFromUrl(window.location.href),
  );
  const closeTodoPanel = useCallback(
    () => setTodoPanelOpen(false),
    [],
  );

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
          onClose={closeTodoPanel}
          onRemove={directionTodos.removeTodo}
          onClear={directionTodos.clearTodos}
        />
      ) : null}
    </>
  );
}

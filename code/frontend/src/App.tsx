import { useEffect, useState } from "react";

import { AppShell } from "./components/layout/AppShell";
import { WorkspacePage } from "./features/workspace/WorkspacePage";
import { useServiceHealth } from "./hooks/useServiceHealth";
import { useWorkspace } from "./hooks/useWorkspace";
import {
  analysisViewFromUrl,
  syncWorkspaceUrl,
} from "./lib/urlState";
import type { AnalysisViewId } from "./types/api";

export default function App() {
  const health = useServiceHealth();
  const workspace = useWorkspace();
  const [activeView, setActiveView] = useState<AnalysisViewId>(() =>
    typeof window === "undefined"
      ? "overview"
      : analysisViewFromUrl(window.location.href),
  );

  useEffect(() => {
    syncWorkspaceUrl(workspace.job?.job_id ?? null, activeView);
  }, [activeView, workspace.job?.job_id]);

  async function startNewSearch() {
    await workspace.startNewSearch();
    setActiveView("overview");
    window.scrollTo({ top: 0, behavior: "smooth" });
    window.setTimeout(() => {
      document
        .querySelector<HTMLInputElement>('input[name="topic"]')
        ?.focus();
    }, 0);
  }

  return (
    <AppShell
      health={health}
      activeView={activeView}
      analysisAvailable={Boolean(workspace.result)}
      onSelectView={setActiveView}
      onNewSearch={startNewSearch}
    >
      <WorkspacePage
        workspace={workspace}
        activeView={activeView}
        onViewChange={setActiveView}
      />
    </AppShell>
  );
}

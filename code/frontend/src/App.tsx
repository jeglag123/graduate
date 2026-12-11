import { AppShell } from "./components/layout/AppShell";
import { WorkspacePage } from "./features/workspace/WorkspacePage";
import { useServiceHealth } from "./hooks/useServiceHealth";

export default function App() {
  const health = useServiceHealth();

  return (
    <AppShell health={health}>
      <WorkspacePage />
    </AppShell>
  );
}

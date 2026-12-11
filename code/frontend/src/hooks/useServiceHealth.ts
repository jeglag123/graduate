import { useCallback, useEffect, useState } from "react";

import { api, isAbortError } from "../api/client";
import type { HealthResponse } from "../types/api";

export type ServiceHealthStatus = "checking" | "online" | "offline";

export interface ServiceHealthState {
  status: ServiceHealthStatus;
  data: HealthResponse | null;
  checkedAt: string | null;
  refresh: () => void;
}

export function useServiceHealth(): ServiceHealthState {
  const [status, setStatus] =
    useState<ServiceHealthStatus>("checking");
  const [data, setData] = useState<HealthResponse | null>(null);
  const [checkedAt, setCheckedAt] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let mounted = true;

    async function checkHealth() {
      try {
        const next = await api.health(controller.signal);
        if (!mounted) {
          return;
        }
        setData(next);
        setStatus("online");
        setCheckedAt(new Date().toISOString());
      } catch (error) {
        if (!mounted || isAbortError(error)) {
          return;
        }
        setData(null);
        setStatus("offline");
        setCheckedAt(new Date().toISOString());
      }
    }

    void checkHealth();
    const interval = window.setInterval(() => {
      void checkHealth();
    }, 30_000);

    return () => {
      mounted = false;
      controller.abort();
      window.clearInterval(interval);
    };
  }, [refreshKey]);

  const refresh = useCallback(() => {
    setStatus("checking");
    setRefreshKey((value) => value + 1);
  }, []);

  return { status, data, checkedAt, refresh };
}

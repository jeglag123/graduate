import { useCallback, useEffect, useState } from "react";

import { api, isAbortError, type HealthSnapshot } from "../api/client";
import type { CapabilitiesResponse } from "../types/api";

export type MobileDiagnosticRequestStatus =
  | "checking"
  | "ready"
  | "error";

export interface MobileDiagnosticsState {
  healthStatus: MobileDiagnosticRequestStatus;
  health: HealthSnapshot | null;
  healthError: string | null;
  capabilitiesStatus: MobileDiagnosticRequestStatus;
  capabilities: CapabilitiesResponse | null;
  capabilitiesError: string | null;
  refresh: () => void;
}

export function useMobileDiagnostics(): MobileDiagnosticsState {
  const [healthStatus, setHealthStatus] =
    useState<MobileDiagnosticRequestStatus>("checking");
  const [health, setHealth] = useState<HealthSnapshot | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [capabilitiesStatus, setCapabilitiesStatus] =
    useState<MobileDiagnosticRequestStatus>("checking");
  const [capabilities, setCapabilities] =
    useState<CapabilitiesResponse | null>(null);
  const [capabilitiesError, setCapabilitiesError] = useState<string | null>(
    null,
  );
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let mounted = true;
    setHealthStatus("checking");
    setCapabilitiesStatus("checking");
    setHealthError(null);
    setCapabilitiesError(null);

    async function load() {
      const [healthResult, capabilitiesResult] = await Promise.allSettled([
        api.healthSnapshot(controller.signal),
        api.capabilities(controller.signal),
      ]);
      if (!mounted) {
        return;
      }
      if (healthResult.status === "fulfilled") {
        setHealth(healthResult.value);
        setHealthStatus("ready");
      } else if (!isAbortError(healthResult.reason)) {
        setHealth(null);
        setHealthStatus("error");
        setHealthError(errorMessage(healthResult.reason));
      }
      if (capabilitiesResult.status === "fulfilled") {
        setCapabilities(capabilitiesResult.value);
        setCapabilitiesStatus("ready");
      } else if (!isAbortError(capabilitiesResult.reason)) {
        setCapabilities(null);
        setCapabilitiesStatus("error");
        setCapabilitiesError(errorMessage(capabilitiesResult.reason));
      }
    }

    void load();
    return () => {
      mounted = false;
      controller.abort();
    };
  }, [refreshKey]);

  const refresh = useCallback(() => {
    setRefreshKey((value) => value + 1);
  }, []);

  return {
    healthStatus,
    health,
    healthError,
    capabilitiesStatus,
    capabilities,
    capabilitiesError,
    refresh,
  };
}

function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  return "请求失败，请确认正式后端仍在运行。";
}

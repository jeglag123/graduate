import { useEffect, useState } from "react";

import { api, isAbortError } from "../api/client";
import type { CapabilitiesResponse } from "../types/api";

export function useCapabilities(): CapabilitiesResponse | null {
  const [capabilities, setCapabilities] =
    useState<CapabilitiesResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let mounted = true;

    async function loadCapabilities() {
      try {
        const next = await api.capabilities(controller.signal);
        if (mounted) {
          setCapabilities(next);
        }
      } catch (error) {
        if (!mounted || isAbortError(error)) {
          return;
        }
        setCapabilities(null);
      }
    }

    void loadCapabilities();
    return () => {
      mounted = false;
      controller.abort();
    };
  }, []);

  return capabilities;
}

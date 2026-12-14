import { useCallback, useEffect, useMemo, useState } from "react";

import { api, ApiError, isAbortError } from "../api/client";
import {
  directionTodoAvailabilityForError,
  type DirectionTodoAvailability,
} from "../lib/directionTodoAvailability";

export function useDirectionTodoAvailability(
  jobIds: readonly string[],
  enabled: boolean,
) {
  const key = useMemo(
    () => [...new Set(jobIds)].sort().join(","),
    [jobIds],
  );
  const [availabilityByJobId, setAvailabilityByJobId] = useState<
    Record<string, DirectionTodoAvailability>
  >({});
  const [retryVersion, setRetryVersion] = useState(0);

  useEffect(() => {
    const ids = key ? key.split(",") : [];
    if (!enabled) {
      return;
    }
    if (ids.length === 0) {
      setAvailabilityByJobId({});
      return;
    }
    const controller = new AbortController();
    setAvailabilityByJobId((current) =>
      Object.fromEntries(
        ids.map((jobId) => [jobId, current[jobId] ?? "checking"]),
      ),
    );
    void Promise.all(
      ids.map(async (
        jobId,
      ): Promise<
        readonly [string, DirectionTodoAvailability] | null
      > => {
        try {
          await api.getResult(jobId, controller.signal);
          return [jobId, "available"] as const;
        } catch (error) {
          if (isAbortError(error)) {
            return null;
          }
          if (error instanceof ApiError) {
            return [
              jobId,
              directionTodoAvailabilityForError(error),
            ] as const;
          }
          return [jobId, "unverified"] as const;
        }
      }),
    ).then((entries) => {
      if (controller.signal.aborted) {
        return;
      }
      const next: Record<string, DirectionTodoAvailability> = {};
      for (const entry of entries) {
        if (entry) {
          next[entry[0]] = entry[1];
        }
      }
      setAvailabilityByJobId(next);
    });
    return () => controller.abort();
  }, [enabled, key, retryVersion]);

  const retry = useCallback(() => {
    setRetryVersion((value) => value + 1);
  }, []);

  return {
    availabilityByJobId,
    retry,
  };
}

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, api, isAbortError } from "../api/client";
import {
  isActiveJobStatus,
  isResultJobStatus,
  isTerminalFailureStatus,
} from "../lib/jobState";
import {
  clearActiveJob,
  loadActiveJobId,
  rememberActiveJob,
} from "../lib/storage";
import { resolveInitialJobId } from "../lib/urlState";
import {
  jobFailureError,
  workspaceErrorFromException,
} from "../lib/workspaceErrors";
import type {
  JobResponse,
  SearchRequestPayload,
  SearchResult,
  WorkspaceErrorState,
} from "../types/api";

export interface WorkspaceController {
  job: JobResponse | null;
  result: SearchResult | null;
  error: WorkspaceErrorState | null;
  pollNotice: string | null;
  isStarting: boolean;
  isCancelling: boolean;
  isResultLoading: boolean;
  recoveryJobId: string | null;
  submitSearch: (payload: SearchRequestPayload) => Promise<JobResponse | null>;
  refreshResult: () => Promise<void>;
  retryFailedSources: () => Promise<JobResponse | null>;
  startDemo: () => Promise<JobResponse | null>;
  startNewSearch: () => Promise<void>;
  restoreJob: (jobId: string) => Promise<boolean>;
  cancelCurrentJob: () => Promise<void>;
  retryPolling: () => void;
  retryError: () => void;
  clearWorkspace: () => void;
  clearError: () => void;
}

export function useWorkspace(): WorkspaceController {
  const [job, setJob] = useState<JobResponse | null>(null);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [error, setError] = useState<WorkspaceErrorState | null>(null);
  const [pollNotice, setPollNotice] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [isResultLoading, setIsResultLoading] = useState(false);
  const [isRestoringJob, setIsRestoringJob] = useState(false);
  const [recoveryJobId, setRecoveryJobId] = useState<string | null>(() =>
    typeof window === "undefined"
      ? null
      : resolveInitialJobId(
          window.location.href,
          loadActiveJobId(),
        ),
  );
  const [pollRetryKey, setPollRetryKey] = useState(0);

  const sessionToken = useRef(0);
  const activeJobId = useRef<string | null>(null);
  const loadedResultJobId = useRef<string | null>(null);
  const initialRestoreStarted = useRef(false);

  const loadResult = useCallback(
    async (jobId: string, token: number) => {
      setIsResultLoading(true);
      try {
        const next = await api.getResult(jobId);
        if (
          token !== sessionToken.current ||
          activeJobId.current !== jobId
        ) {
          return;
        }
        setResult(next);
        setError(null);
      } catch (caught) {
        if (
          token !== sessionToken.current ||
          activeJobId.current !== jobId
        ) {
          return;
        }
        setResult((current) =>
          current?.job_id === jobId ? current : null,
        );
        setError(
          workspaceErrorFromException(
            caught,
            "结果读取失败",
            "result",
          ),
        );
      } finally {
        if (token === sessionToken.current) {
          setIsResultLoading(false);
        }
      }
    },
    [],
  );

  const restoreJob = useCallback(
    async (jobId: string): Promise<boolean> => {
      const previousJobId = activeJobId.current;
      if (previousJobId && previousJobId !== jobId) {
        try {
          await api.cancelJob(previousJobId);
        } catch (caught) {
          if (!(caught instanceof ApiError && caught.status === 404)) {
            setError(workspaceErrorFromException(caught, "切换任务失败"));
            return false;
          }
        }
        clearActiveJob();
      }
      const token = sessionToken.current + 1;
      sessionToken.current = token;
      activeJobId.current = jobId;
      setRecoveryJobId(jobId);
      loadedResultJobId.current = null;
      rememberActiveJob(jobId);
      setIsRestoringJob(true);
      setIsResultLoading(false);
      setIsStarting(false);
      setIsCancelling(false);
      setJob(null);
      setResult(null);
      setError(null);
      setPollNotice(null);
      try {
        const next = await api.getJob(jobId);
        if (
          token !== sessionToken.current ||
          activeJobId.current !== jobId
        ) {
          return false;
        }
        setJob(next);
        setRecoveryJobId(null);
        if (isTerminalFailureStatus(next.status)) {
          setResult(null);
          setError(jobFailureError(next));
          clearActiveJob();
        }
        return true;
      } catch (caught) {
        if (
          token !== sessionToken.current ||
          activeJobId.current !== jobId
        ) {
          return false;
        }
        if (
          caught instanceof ApiError &&
          caught.status !== 404 &&
          caught.code !== "job_not_found"
        ) {
          setError(
            workspaceErrorFromException(
              caught,
              "上次任务恢复失败",
              "restore",
            ),
          );
          return false;
        }
        activeJobId.current = null;
        setRecoveryJobId(null);
        clearActiveJob();
        setError(
          workspaceErrorFromException(
            caught,
            "上次任务恢复失败",
            "restore",
          ),
        );
        return false;
      } finally {
        if (token === sessionToken.current) {
          setIsRestoringJob(false);
        }
      }
    },
    [],
  );

  useEffect(() => {
    if (initialRestoreStarted.current) {
      return;
    }
    initialRestoreStarted.current = true;
    const currentUrl =
      typeof window === "undefined" ? "" : window.location.href;
    const initialJobId = resolveInitialJobId(
      currentUrl,
      loadActiveJobId(),
    );
    if (initialJobId) {
      void restoreJob(initialJobId);
    }
  }, [restoreJob]);

  useEffect(() => {
    if (!job || !isActiveJobStatus(job.status)) {
      return;
    }

    const jobId = job.job_id;
    const token = sessionToken.current;
    let disposed = false;
    let timer: number | undefined;
    let failures = 0;

    async function poll() {
      try {
        const next = await api.getJob(jobId);
        if (
          disposed ||
          token !== sessionToken.current ||
          activeJobId.current !== jobId
        ) {
          return;
        }
        failures = 0;
        setPollNotice(null);
        setJob(next);
        if (isActiveJobStatus(next.status)) {
          timer = window.setTimeout(poll, 1_000);
        }
      } catch (caught) {
        if (
          disposed ||
          token !== sessionToken.current ||
          activeJobId.current !== jobId ||
          isAbortError(caught)
        ) {
          return;
        }
        failures += 1;
        if (failures >= 3) {
          setPollNotice(null);
          setError({
            title: "任务进度暂时无法更新",
            message:
              "连续三次未收到任务状态。请检查本地 API 后重试，任务仍可能在后端继续执行。",
            code: "poll_failed",
            canRetry: true,
            retryAction: "poll",
          });
          return;
        }
        setPollNotice(`连接波动，正在第 ${failures + 1} 次重试进度…`);
        timer = window.setTimeout(poll, failures * 1_500);
      }
    }

    timer = window.setTimeout(poll, 450);
    return () => {
      disposed = true;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [job?.job_id, job?.status, pollRetryKey]);

  useEffect(() => {
    if (!job || tokenForJobIsStale(job, activeJobId, sessionToken)) {
      return;
    }
    if (isResultJobStatus(job.status)) {
      if (loadedResultJobId.current !== job.job_id) {
        loadedResultJobId.current = job.job_id;
        void loadResult(job.job_id, sessionToken.current);
      }
      return;
    }
    if (isTerminalFailureStatus(job.status)) {
      setResult(null);
      setError(jobFailureError(job));
      clearActiveJob();
    }
  }, [job?.job_id, job?.status, loadResult]);

  const startJob = useCallback(
    async (
      creator: () => Promise<JobResponse>,
      failureTitle = "任务创建失败",
    ): Promise<JobResponse | null> => {
      const token = sessionToken.current + 1;
      const previousJobId = activeJobId.current;
      sessionToken.current = token;
      setIsStarting(true);
      setIsResultLoading(false);
      setIsCancelling(false);
      setError(null);
      setPollNotice(null);
      try {
        if (previousJobId) {
          try {
            await api.cancelJob(previousJobId);
          } catch (caught) {
            if (!(caught instanceof ApiError && caught.status === 404)) {
              throw caught;
            }
          }
          if (token !== sessionToken.current) {
            return null;
          }
          clearActiveJob();
        }
        const created = await creator();
        if (token !== sessionToken.current) {
          return null;
        }
        activeJobId.current = created.job_id;
        loadedResultJobId.current = null;
        setRecoveryJobId(null);
        rememberActiveJob(created.job_id);
        setJob(created);
        setResult(null);
        return created;
      } catch (caught) {
        if (token !== sessionToken.current) {
          return null;
        }
        setError(workspaceErrorFromException(caught, failureTitle));
        setPollRetryKey((value) => value + 1);
        return null;
      } finally {
        if (token === sessionToken.current) {
          setIsStarting(false);
        }
      }
    },
    [],
  );

  const refreshResult = useCallback(async () => {
    const jobId = activeJobId.current;
    if (!jobId) {
      throw new Error("no active result to refresh");
    }
    const token = sessionToken.current;
    const next = await api.getResult(jobId);
    if (
      token !== sessionToken.current ||
      activeJobId.current !== jobId
    ) {
      throw new Error("result refresh was superseded");
    }
    if (
      !next ||
      next.job_id !== jobId ||
      !Array.isArray(next.papers)
    ) {
      throw new Error("result refresh returned an invalid payload");
    }
    setResult(next);
    setError(null);
  }, []);

  const submitSearch = useCallback(
    (payload: SearchRequestPayload) =>
      startJob(() => api.createSearch(payload)),
    [startJob],
  );

  const retryFailedSources = useCallback(async () => {
    const currentJobId = activeJobId.current;
    if (!currentJobId) {
      return null;
    }
    const token = sessionToken.current + 1;
    sessionToken.current = token;
    setIsStarting(true);
    setError(null);
    setPollNotice(null);
    try {
      const created = await api.retryFailedSources(currentJobId);
      if (token !== sessionToken.current) {
        return null;
      }
      activeJobId.current = created.job_id;
      loadedResultJobId.current = null;
      setRecoveryJobId(null);
      rememberActiveJob(created.job_id);
      setJob(created);
      setResult(null);
      return created;
    } catch (caught) {
      if (token !== sessionToken.current) {
        return null;
      }
      setError(
        workspaceErrorFromException(
          caught,
          "重试失败来源失败",
        ),
      );
      return null;
    } finally {
      if (token === sessionToken.current) {
        setIsStarting(false);
      }
    }
  }, []);

  const startDemo = useCallback(
    () => startJob(() => api.createDemo()),
    [startJob],
  );

  const cancelCurrentJob = useCallback(async () => {
    const currentJobId = activeJobId.current;
    if (!currentJobId || !job || !isActiveJobStatus(job.status)) {
      return;
    }
    setIsCancelling(true);
    try {
      const cancelled = await api.cancelJob(currentJobId);
      if (activeJobId.current !== currentJobId) {
        return;
      }
      setJob(cancelled);
      clearActiveJob();
    } catch (caught) {
      setError(workspaceErrorFromException(caught, "取消任务失败"));
    } finally {
      setIsCancelling(false);
    }
  }, [job]);

  const retryPolling = useCallback(() => {
    setError(null);
    setPollNotice(null);
    setPollRetryKey((value) => value + 1);
  }, []);

  const retryError = useCallback(() => {
    const action = error?.retryAction;
    if (action === "poll") {
      retryPolling();
      return;
    }
    setError(null);
    setPollNotice(null);
    const currentJobId = activeJobId.current;
    if (!currentJobId) {
      return;
    }
    if (action === "result") {
      loadedResultJobId.current = currentJobId;
      void loadResult(currentJobId, sessionToken.current);
      return;
    }
    if (action === "restore") {
      void restoreJob(currentJobId);
    }
  }, [error?.retryAction, loadResult, restoreJob, retryPolling]);

  const clearWorkspace = useCallback(() => {
    sessionToken.current += 1;
    activeJobId.current = null;
    loadedResultJobId.current = null;
    setJob(null);
    setResult(null);
    setError(null);
    setPollNotice(null);
    setIsStarting(false);
    setIsCancelling(false);
    setIsResultLoading(false);
    setIsRestoringJob(false);
    setRecoveryJobId(null);
    clearActiveJob();
  }, []);

  const startNewSearch = useCallback(async () => {
    const currentJobId = activeJobId.current;
    if (currentJobId) {
      try {
        await api.cancelJob(currentJobId);
      } catch (caught) {
        if (!(caught instanceof ApiError && caught.status === 404)) {
          setError(workspaceErrorFromException(caught, "结束当前任务失败"));
          return;
        }
      }
    }
    clearWorkspace();
  }, [clearWorkspace]);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    job,
    result,
    error,
    pollNotice,
    isStarting,
    isCancelling,
    isResultLoading: isResultLoading || isRestoringJob,
    recoveryJobId,
    submitSearch,
    refreshResult,
    retryFailedSources,
    startDemo,
    startNewSearch,
    restoreJob,
    cancelCurrentJob,
    retryPolling,
    retryError,
    clearWorkspace,
    clearError,
  };
}

function tokenForJobIsStale(
  job: JobResponse,
  activeJobId: { current: string | null },
  sessionToken: { current: number },
): boolean {
  return (
    activeJobId.current !== job.job_id ||
    sessionToken.current < 1
  );
}

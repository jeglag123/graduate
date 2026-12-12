import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, api, isAbortError } from "../api/client";
import {
  clearActiveJob,
  loadActiveJobId,
  rememberActiveJob,
} from "../lib/storage";
import { resolveInitialJobId } from "../lib/urlState";
import type {
  JobResponse,
  SearchRequestPayload,
  SearchResult,
  WorkspaceErrorState,
} from "../types/api";

const ACTIVE_JOB_STATUSES = new Set(["queued", "running"]);
const RESULT_JOB_STATUSES = new Set(["completed", "partial"]);
const TERMINAL_FAILURE_STATUSES = new Set([
  "failed",
  "cancelled",
  "timed_out",
]);

export interface WorkspaceController {
  job: JobResponse | null;
  result: SearchResult | null;
  error: WorkspaceErrorState | null;
  pollNotice: string | null;
  isStarting: boolean;
  isCancelling: boolean;
  isResultLoading: boolean;
  submitSearch: (payload: SearchRequestPayload) => Promise<JobResponse | null>;
  retryFailedSources: () => Promise<JobResponse | null>;
  startDemo: () => Promise<JobResponse | null>;
  startNewSearch: () => Promise<void>;
  restoreJob: (jobId: string) => Promise<boolean>;
  cancelCurrentJob: () => Promise<void>;
  retryPolling: () => void;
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
        setResult(null);
        setError(toWorkspaceError(caught, "结果读取失败"));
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
            setError(toWorkspaceError(caught, "切换任务失败"));
            return false;
          }
        }
        clearActiveJob();
      }
      const token = sessionToken.current + 1;
      sessionToken.current = token;
      activeJobId.current = jobId;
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
        if (TERMINAL_FAILURE_STATUSES.has(next.status)) {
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
          setError(toWorkspaceError(caught, "上次任务恢复失败"));
          return false;
        }
        activeJobId.current = null;
        clearActiveJob();
        setError(toWorkspaceError(caught, "上次任务恢复失败"));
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
    if (!job || !ACTIVE_JOB_STATUSES.has(job.status)) {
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
        if (ACTIVE_JOB_STATUSES.has(next.status)) {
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
    if (RESULT_JOB_STATUSES.has(job.status)) {
      if (loadedResultJobId.current !== job.job_id) {
        loadedResultJobId.current = job.job_id;
        void loadResult(job.job_id, sessionToken.current);
      }
      return;
    }
    if (TERMINAL_FAILURE_STATUSES.has(job.status)) {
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
      activeJobId.current = null;
      loadedResultJobId.current = null;
      setIsStarting(true);
      setIsResultLoading(false);
      setIsCancelling(false);
      setJob(null);
      setResult(null);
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
        rememberActiveJob(created.job_id);
        setJob(created);
        return created;
      } catch (caught) {
        if (token !== sessionToken.current) {
          return null;
        }
        setError(toWorkspaceError(caught, failureTitle));
        return null;
      } finally {
        if (token === sessionToken.current) {
          setIsStarting(false);
        }
      }
    },
    [],
  );

  const submitSearch = useCallback(
    (payload: SearchRequestPayload) =>
      startJob(() => api.createSearch(payload)),
    [startJob],
  );

  const retryFailedSources = useCallback(() => {
    const currentJobId = activeJobId.current;
    if (!currentJobId) {
      return Promise.resolve(null);
    }
    return startJob(
      () => api.retryFailedSources(currentJobId),
      "重试失败来源失败",
    );
  }, [startJob]);

  const startDemo = useCallback(
    () => startJob(() => api.createDemo()),
    [startJob],
  );

  const cancelCurrentJob = useCallback(async () => {
    const currentJobId = activeJobId.current;
    if (!currentJobId || !job || !ACTIVE_JOB_STATUSES.has(job.status)) {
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
      setError(toWorkspaceError(caught, "取消任务失败"));
    } finally {
      setIsCancelling(false);
    }
  }, [job]);

  const retryPolling = useCallback(() => {
    setError(null);
    setPollNotice(null);
    setPollRetryKey((value) => value + 1);
  }, []);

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
    clearActiveJob();
  }, []);

  const startNewSearch = useCallback(async () => {
    const currentJobId = activeJobId.current;
    if (currentJobId) {
      try {
        await api.cancelJob(currentJobId);
      } catch (caught) {
        if (!(caught instanceof ApiError && caught.status === 404)) {
          setError(toWorkspaceError(caught, "结束当前任务失败"));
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
    submitSearch,
    retryFailedSources,
    startDemo,
    startNewSearch,
    restoreJob,
    cancelCurrentJob,
    retryPolling,
    clearWorkspace,
    clearError,
  };
}

function toWorkspaceError(
  caught: unknown,
  fallbackTitle: string,
): WorkspaceErrorState {
  if (caught instanceof ApiError) {
    return {
      title: fallbackTitle,
      message: caught.message,
      code: caught.code,
      fieldErrors: caught.fieldErrors,
      canRetry: caught.isNetworkError,
    };
  }
  return {
    title: fallbackTitle,
    message: caught instanceof Error ? caught.message : "发生未知错误",
    canRetry: true,
  };
}

function jobFailureError(job: JobResponse): WorkspaceErrorState {
  const latest = job.errors[job.errors.length - 1];
  const restrictedSource = job.sources.find(
    (source) => source.error_code === "network_restricted",
  );
  const legacyRestrictedSource = job.sources.some((source) =>
    /10013|access permissions/i.test(source.error ?? ""),
  );
  if (
    latest?.code === "network_restricted" ||
    restrictedSource ||
    legacyRestrictedSource
  ) {
    return {
      title: "网络策略限制了外部学术 API",
      message: "后端已识别为受限网络，并停止继续重试底层连接。",
      code: "network_restricted",
      canRetry: false,
      recoverySteps: [
        "在普通 PowerShell 中，从仓库根目录运行 code\\start.ps1。",
        "如果系统仍禁止学术 API 套接字访问，请使用“打开离线演示”完成功能验收。",
      ],
    };
  }
  if (job.status === "cancelled") {
    return {
      title: "任务已取消",
      message: "已停止等待本次检索。你可以调整条件后重新提交。",
      code: "cancelled",
    };
  }
  if (job.status === "timed_out") {
    return {
      title: "任务超过时间预算",
      message:
        latest?.message ??
        "外部数据源响应较慢。可以减少来源或返回上限后重试。",
      code: "timeout",
      canRetry: true,
    };
  }
  return {
    title: "检索失败",
    message:
      latest?.message ??
      "所有数据来源均未返回可用结果，请检查网络或稍后重试。",
    code: latest?.code ?? "job_failed",
    canRetry: true,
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

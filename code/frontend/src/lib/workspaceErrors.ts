import { ApiError } from "../api/client";
import type {
  JobResponse,
  WorkspaceErrorState,
} from "../types/api";

export function workspaceErrorFromException(
  caught: unknown,
  fallbackTitle: string,
  retryAction?: WorkspaceErrorState["retryAction"],
): WorkspaceErrorState {
  if (caught instanceof ApiError) {
    return {
      title: fallbackTitle,
      message: caught.message,
      code: caught.code,
      fieldErrors: caught.fieldErrors,
      canRetry: caught.isNetworkError,
      retryAction,
    };
  }
  return {
    title: fallbackTitle,
    message: caught instanceof Error ? caught.message : "发生未知错误",
    canRetry: true,
    retryAction,
  };
}

export function jobFailureError(job: JobResponse): WorkspaceErrorState {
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
  const rateLimitedSources = job.sources.filter(
    (source) => source.error_code === "rate_limited",
  );
  if (
    latest?.code === "rate_limited" ||
    (
      rateLimitedSources.length > 0 &&
      rateLimitedSources.length === job.sources.length
    )
  ) {
    return {
      title: "上游限流",
      message:
        "上游限流，稍后重试。若持续发生，请配置来源凭据或减少每源返回数量。",
      code: "rate_limited",
      canRetry: true,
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

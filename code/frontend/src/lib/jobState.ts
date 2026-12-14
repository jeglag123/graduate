import type {
  JobResponse,
  JobStatus,
  SearchResult,
  SourceProgress,
} from "../types/api";
import {
  isRetiredSource,
  sourceLabel,
} from "./sources";

const ACTIVE_JOB_STATUSES = new Set<JobStatus>(["queued", "running"]);
const RESULT_JOB_STATUSES = new Set<JobStatus>(["completed", "partial"]);
const TERMINAL_FAILURE_STATUSES = new Set<JobStatus>([
  "failed",
  "cancelled",
  "timed_out",
]);

export function isActiveJobStatus(status: JobStatus): boolean {
  return ACTIVE_JOB_STATUSES.has(status);
}

export function isResultJobStatus(status: JobStatus): boolean {
  return RESULT_JOB_STATUSES.has(status);
}

export function isTerminalFailureStatus(status: JobStatus): boolean {
  return TERMINAL_FAILURE_STATUSES.has(status);
}

export function hasFailedSource(
  job: Pick<JobResponse, "sources">,
): boolean {
  return job.sources.some(
    (source) =>
      (source.status === "failed" || source.status === "timed_out")
      && !source.retired
      && !isRetiredSource(source.source),
  );
}

export function sourceHealthRows(
  job: Pick<JobResponse, "sources"> | null | undefined,
  result: Pick<SearchResult, "sources"> | null | undefined,
): SourceProgress[] {
  if (result?.sources.length) {
    return result.sources.map((source) => ({
      ...source,
      elapsed_seconds:
        source.elapsed_ms === null
          ? null
          : source.elapsed_ms / 1000,
    }));
  }
  return job?.sources ?? [];
}

export function retrySourceNotice(
  retriedSources: readonly string[] | undefined,
): string | null {
  const sources = Array.from(new Set(retriedSources ?? []));
  if (sources.length === 0) {
    return null;
  }
  const labels = sources.map(
    (source) => sourceLabel(source),
  );
  return (
    `本次仅重试 ${labels.join("、")}；` +
    "其余来源沿用重试前结果。"
  );
}

export function partialCompletionNotice(
  job: Pick<JobResponse, "status" | "sources">,
  result?: Pick<SearchResult, "sources"> | null,
): string | null {
  if (job.status !== "partial") {
    return null;
  }
  const sources = sourceHealthRows(job, result);
  const failed = sources.filter(
    (source) =>
      !source.retired
      && !isRetiredSource(source.source)
      && (
        source.status === "failed"
        || source.status === "timed_out"
      ),
  );
  const rateLimited = failed.filter(
    (source) => source.error_code === "rate_limited",
  );
  const completed = sources.filter(
    (source) =>
      !source.retired
      && !isRetiredSource(source.source)
      && (
        source.status === "success"
        || source.status === "empty"
      ),
  );
  if (failed.length === 0) {
    return "结果已生成，但部分分析组件未完成；当前统计只使用可用证据。";
  }
  if (rateLimited.length === failed.length) {
    return (
      `上游限流，稍后可重试。${completed.length} 个来源已完成，` +
      "当前统计基于已返回的可用结果。"
    );
  }
  if (rateLimited.length > 0) {
    return (
      `部分来源完成；其中 ${rateLimited.length} 个来源上游限流，` +
      `稍后可重试。当前统计基于 ${completed.length} 个已完成来源。`
    );
  }
  return (
    `部分来源完成；${failed.length} 个来源未返回可用结果，` +
    "当前统计基于已完成来源。逐源原因保留在来源健康面板和导出报告中。"
  );
}

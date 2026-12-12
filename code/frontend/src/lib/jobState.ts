import type { JobResponse, JobStatus } from "../types/api";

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
  return job.sources.some((source) => source.status === "failed");
}

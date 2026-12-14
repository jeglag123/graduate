import { useEffect, useRef } from "react";
import {
  CircleStop,
  Clock3,
  LoaderCircle,
  Timer,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { Skeleton } from "../../components/ui/Skeleton";
import { StatusBadge } from "../../components/ui/StatusBadge";
import {
  formatDuration,
  jobStatusLabel,
  jobStatusTone,
  stageLabel,
} from "../../lib/format";
import type { JobResponse } from "../../types/api";
import { SourceHealth } from "../search/SourceHealth";

interface JobProgressProps {
  job: JobResponse;
  isCancelling: boolean;
  pollNotice: string | null;
  onCancel: () => void;
}

export function JobProgress({
  job,
  isCancelling,
  pollNotice,
  onCancel,
}: JobProgressProps) {
  const progress = Math.max(0, Math.min(100, job.progress));
  const isQueued = job.sources.every((source) => source.status === "queued");
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    headingRef.current?.focus();
  }, []);

  return (
    <div className="space-y-5">
      <section className="workspace-panel overflow-hidden scroll-mt-32">
        <div className="border-b border-line px-5 py-5 sm:px-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge
                  label={jobStatusLabel(job.status)}
                  tone={jobStatusTone(job.status)}
                  icon={
                    <LoaderCircle
                      size={12}
                      strokeWidth={2}
                      className={job.status === "running" ? "animate-spin" : ""}
                      aria-hidden="true"
                    />
                  }
                />
                {job.is_demo ? (
                  <StatusBadge
                    label="离线演示"
                    tone="citation"
                  />
                ) : null}
              </div>
              <h1
                ref={headingRef}
                tabIndex={-1}
                className="app-focus-heading mt-3 break-words text-[24px] font-semibold leading-tight tracking-[-0.025em] text-ink outline-none sm:text-[28px]"
              >
                正在检索「{job.topic}」
              </h1>
              <p
                className="mt-2 text-sm leading-6 text-ink-muted"
                aria-live="polite"
              >
                {stageLabel(job.current_stage)}。任务会在后台继续，页面可保持打开。
              </p>
            </div>
            <Button
              variant="danger"
              size="sm"
              onClick={onCancel}
              disabled={isCancelling}
              leadingIcon={
                isCancelling ? (
                  <LoaderCircle
                    size={14}
                    strokeWidth={2}
                    className="animate-spin"
                    aria-hidden="true"
                  />
                ) : (
                  <CircleStop
                    size={14}
                    strokeWidth={1.9}
                    aria-hidden="true"
                  />
                )
              }
            >
              {isCancelling ? "正在取消" : "取消任务"}
            </Button>
          </div>
        </div>

        <div className="px-5 py-5 sm:px-6">
          <div className="flex items-end justify-between gap-4">
            <div>
              <p className="text-xs font-medium text-ink-muted">整体进度</p>
              <p className="mt-1 text-2xl font-semibold tabular-nums tracking-[-0.025em] text-ink">
                {progress}%
              </p>
            </div>
            <div className="flex flex-wrap justify-end gap-x-4 gap-y-1 text-right text-[11px] text-ink-muted">
              <span className="inline-flex items-center gap-1">
                <Timer size={12} strokeWidth={1.8} aria-hidden="true" />
                预算 {formatDuration(job.timeout_seconds)}
              </span>
              <span className="inline-flex items-center gap-1">
                <Clock3 size={12} strokeWidth={1.8} aria-hidden="true" />
                {job.duration_seconds
                  ? `已用 ${formatDuration(job.duration_seconds)}`
                  : "正在计时"}
              </span>
            </div>
          </div>
          <div
            className="mt-3 h-1.5 overflow-hidden rounded-[4px] bg-line"
            role="progressbar"
            aria-label="任务整体进度"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress}
            aria-valuetext={`${progress}%，${stageLabel(job.current_stage)}`}
          >
            <div
              className="h-full rounded-[4px] bg-accent transition-[width] duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          {pollNotice ? (
            <p
              className="mt-3 text-xs leading-5 text-warning-strong"
              aria-live="polite"
            >
              {pollNotice}
            </p>
          ) : null}
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.45fr)_minmax(260px,0.8fr)]">
        <section className="workspace-panel px-5 py-5 sm:px-6">
          <h2 className="text-sm font-semibold text-ink">数据源进度</h2>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            每个来源独立执行；单个来源失败不会阻断其他来源。
          </p>
          <div className="mt-4">
            <SourceHealth
              selectedSources={job.sources.map((source) => source.source)}
              progress={job.sources}
              isDemo={job.is_demo}
              retriedSources={job.retry_sources}
              embedded
            />
          </div>
          {isQueued ? (
            <div
              className="mt-5 space-y-3 border-t border-line pt-5"
              aria-label="正在等待任务调度"
            >
              <Skeleton className="h-3 w-2/3" />
              <Skeleton className="h-3 w-1/2" />
              <Skeleton className="h-3 w-3/5" />
            </div>
          ) : null}
        </section>

        <section className="workspace-panel px-5 py-5 sm:px-6">
          <h2 className="text-sm font-semibold text-ink">本次任务</h2>
          <dl className="mt-4 space-y-4 text-xs">
            <div>
              <dt className="text-ink-muted">任务超时</dt>
              <dd className="mt-1 font-medium tabular-nums text-ink">
                {formatDuration(job.timeout_seconds)}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">任务编号</dt>
              <dd className="mt-1 break-all font-mono text-[11px] leading-5 text-ink">
                {job.job_id}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">数据模式</dt>
              <dd className="mt-1 font-medium text-ink">
                {job.is_demo ? "本地 fixture" : "多源在线检索"}
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  );
}

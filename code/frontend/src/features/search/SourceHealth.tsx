import { lazy, Suspense, useId } from "react";
import {
  Ban,
  CheckCircle2,
  CircleDashed,
  CircleX,
  Clock3,
  LoaderCircle,
  MinusCircle,
  RadioTower,
} from "lucide-react";

import { StatusBadge } from "../../components/ui/StatusBadge";
import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import { buildSourceCsv, csvFileName } from "../../lib/csv";
import {
  formatDuration,
  sourceStatusLabel,
  sourceStatusTone,
} from "../../lib/format";
import {
  getSourceDefinition,
  isRetiredSource,
} from "../../lib/sources";
import { retrySourceNotice } from "../../lib/jobState";
import type {
  CapabilitiesResponse,
  DisplaySourceId,
  SourceProgress,
  SourceStatus,
} from "../../types/api";

const SourceHealthBarChart = lazy(() =>
  import("../../charts/SourceHealthBarChart").then((module) => ({
    default: module.SourceHealthBarChart,
  })),
);

interface SourceHealthProps {
  selectedSources: DisplaySourceId[];
  progress: SourceProgress[];
  jobId?: string;
  topic?: string;
  isDemo?: boolean;
  embedded?: boolean;
  capabilities?: CapabilitiesResponse | null;
  retriedSources?: string[];
  sourceScope?: "current" | "merged";
}

export function SourceHealth({
  selectedSources,
  progress,
  jobId,
  topic,
  isDemo = false,
  embedded = false,
  capabilities = null,
  retriedSources = [],
  sourceScope = "current",
}: SourceHealthProps) {
  const headingId = useId();
  const retryNotice = retrySourceNotice(retriedSources);
  const rows =
    progress.length > 0
      ? progress
      : selectedSources.map<SourceProgress>((source) => ({
          source,
          status: "queued",
          fetched_count: 0,
          quality_retained_count: 0,
          deduplicated_count: 0,
          filtered_count: 0,
          filter_reasons: {},
          elapsed_seconds: null,
          elapsed_ms: null,
          retryable: false,
          error: null,
          error_code: null,
        }));
  const activeRows = rows.filter(
    (source) =>
      !source.retired && !isRetiredSource(source.source),
  );
  const showChart = activeRows.some(
    (source) => source.status !== "queued",
  );

  return (
    <section
      className={embedded ? "min-w-0" : "workspace-side-section"}
      aria-labelledby={headingId}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2
            id={headingId}
            className="text-sm font-semibold text-ink"
          >
            来源健康
          </h2>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            {isDemo
              ? "本地样例数据，不访问外部 API"
              : sourceScope === "merged"
                ? "合并后的结果来源"
              : progress.length > 0
                ? "当前任务的逐源状态"
                : "提交后逐个检测连接与返回"}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {showChart && jobId ? (
            <CsvDownloadButton
              content={buildSourceCsv(rows)}
              filename={csvFileName(
                jobId,
                topic ?? "analysis",
                "sources",
              )}
              label="来源"
            />
          ) : null}
          <RadioTower
            size={16}
            strokeWidth={1.8}
            className="mt-0.5 text-ink-faint"
            aria-hidden="true"
          />
        </div>
      </div>

      {retryNotice ? (
        <p className="mt-3 rounded-[6px] border border-citation/20 bg-citation-soft px-3 py-2 text-[11px] leading-5 text-citation-strong">
          {retryNotice}
        </p>
      ) : null}

      {rows.length === 0 ? (
        <p className="mt-4 rounded-[6px] border border-dashed border-line-strong px-3 py-3 text-xs leading-5 text-ink-muted">
          尚未选择数据来源。
        </p>
      ) : (
        <ul className="source-health-list mt-3 divide-y divide-line">
          {rows.map((source) => {
            const definition = getSourceDefinition(source.source);
            const retired =
              source.retired || isRetiredSource(source.source);
            return (
              <li
                key={source.source}
                className="source-health-row gap-3 py-3"
              >
                <div className="flex min-w-0 items-start gap-2.5">
                  <SourceStatusIcon
                    status={source.status}
                    retired={retired}
                  />
                  <div className="min-w-0">
                    <p className="break-words text-xs font-semibold text-ink">
                      {definition.label}
                    </p>
                    <p
                      className="mt-0.5 break-words text-[11px] leading-4 text-ink-muted"
                      title={
                        retired
                          ? "仅保留历史记录，不再请求或重试"
                          : source.error_code === "network_restricted"
                            ? "外部网络连接被系统限制"
                            : source.error_code === "rate_limited"
                              ? "上游限流，稍后可重试"
                              : source.error ?? undefined
                      }
                    >
                      {retired
                        ? "仅保留历史记录，不再请求或重试"
                        : source.status === "success" ||
                            source.status === "empty"
                          ? `${source.fetched_count} 抓取 · ${source.quality_retained_count} 质量保留 · ${source.deduplicated_count} 去重贡献 · ${source.filtered_count} 过滤 · ${formatSourceElapsed(source.elapsed_ms, source.elapsed_seconds)}`
                          : source.status === "running"
                            ? "正在等待响应"
                            : source.status === "queued"
                              ? "等待任务调度"
                              : friendlySourceError(
                                  source.error,
                                  source.error_code,
                                ) +
                                (source.retryable ? " · 可重试" : "")}
                    </p>
                  </div>
                </div>
                <StatusBadge
                  label={
                    retired
                      ? "已停用"
                      : source.error_code === "rate_limited"
                      ? "上游限流"
                      : source.error_code === "network_restricted"
                        ? "网络受限"
                        : sourceStatusLabel(source.status)
                  }
                  tone={
                    retired
                      ? "neutral"
                      : source.error_code === "rate_limited"
                      ? "warning"
                      : source.error_code === "network_restricted"
                        ? "danger"
                        : sourceStatusTone(source.status)
                  }
                  className="source-health-status self-start"
                />
              </li>
            );
          })}
        </ul>
      )}
      {showChart ? (
        <Suspense
          fallback={
            <p className="mt-4 border-t border-line pt-4 text-xs text-ink-muted">
              正在准备来源图表…
            </p>
          }
        >
          <SourceHealthBarChart rows={activeRows} />
        </Suspense>
      ) : null}
      {capabilities && selectedSources.includes("openalex") ? (
        <div
          className="mt-3 space-y-1 border-t border-line pt-3 text-[10px] leading-4 text-ink-faint"
          aria-label="来源配置"
        >
          {selectedSources.includes("openalex") ? (
            <p>
              {capabilities.openalex_mailto_configured
                ? "OpenAlex mailto 已配置，使用礼貌池请求。"
                : "OpenAlex mailto 未配置；建议服务端设置 OPENALEX_MAILTO。"}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}

function formatSourceElapsed(
  elapsedMs: number | null,
  elapsedSeconds: number | null,
): string {
  const milliseconds =
    elapsedMs ?? (
      elapsedSeconds === null ? null : elapsedSeconds * 1000
    );
  if (milliseconds === null) {
    return "耗时未记录";
  }
  if (milliseconds < 1000) {
    return `${Math.max(1, Math.round(milliseconds))} ms`;
  }
  return formatDuration(milliseconds / 1000);
}

function friendlySourceError(
  error: string | null,
  errorCode: string | null,
): string {
  if (errorCode === "network_restricted") {
    return "外部网络连接被系统限制";
  }
  if (errorCode === "rate_limited") {
    return "上游限流，稍后可重试";
  }
  if (!error) {
    return "未返回可用结果";
  }
  if (/10013|access permissions/i.test(error)) {
    return "外部网络连接被系统限制";
  }
  return error;
}

function SourceStatusIcon({
  status,
  retired = false,
}: {
  status: SourceStatus;
  retired?: boolean;
}) {
  const common = {
    size: 16,
    strokeWidth: 1.9,
    "aria-hidden": true,
  } as const;
  if (retired) {
    return (
      <Ban
        {...common}
        className="mt-0.5 shrink-0 text-ink-faint"
      />
    );
  }
  if (status === "running") {
    return (
      <LoaderCircle
        {...common}
        className="mt-0.5 shrink-0 animate-spin text-accent"
      />
    );
  }
  if (status === "success") {
    return (
      <CheckCircle2
        {...common}
        className="mt-0.5 shrink-0 text-growth-strong"
      />
    );
  }
  if (status === "empty") {
    return (
      <MinusCircle
        {...common}
        className="mt-0.5 shrink-0 text-warning-strong"
      />
    );
  }
  if (status === "failed" || status === "timed_out") {
    return (
      <CircleX
        {...common}
        className="mt-0.5 shrink-0 text-danger"
      />
    );
  }
  if (status === "cancelled") {
    return (
      <Ban
        {...common}
        className="mt-0.5 shrink-0 text-ink-faint"
      />
    );
  }
  if (status === "queued") {
    return (
      <CircleDashed
        {...common}
        className="mt-0.5 shrink-0 text-ink-faint"
      />
    );
  }
  return (
    <Clock3
      {...common}
      className="mt-0.5 shrink-0 text-ink-faint"
    />
  );
}

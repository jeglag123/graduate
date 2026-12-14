import { CHART_COLORS } from "../charts/chartTokens";
import type { SourceProgress, SourceStatus } from "../types/api";
import {
  formatDuration,
  sourceStatusLabel,
  sourceStatusTone,
  type StatusTone,
} from "./format";
import { qualityLabel } from "./qualityLabels";
import {
  getSourceDefinition,
  isRetiredSource,
} from "./sources";


export type SourceHealthState =
  | "success"
  | "empty"
  | "failed"
  | "filtered";

export interface SourceHealthStateStyle {
  label: string;
  color: string;
  tone: StatusTone;
}

export const SOURCE_HEALTH_STATE_STYLES: Record<
  SourceHealthState,
  SourceHealthStateStyle
> = {
  success: {
    label: "成功",
    color: CHART_COLORS.growth,
    tone: "growth",
  },
  empty: {
    label: "空结果",
    color: CHART_COLORS.warning,
    tone: "warning",
  },
  failed: {
    label: "失败",
    color: CHART_COLORS.danger,
    tone: "danger",
  },
  filtered: {
    label: "质量过滤",
    color: CHART_COLORS.citation,
    tone: "citation",
  },
};

export const sourceHealthLegend = (
  ["success", "empty", "failed", "filtered"] as const
).map((state) => ({
  state,
  ...SOURCE_HEALTH_STATE_STYLES[state],
}));

export interface SourceHealthCounts {
  completed: number;
  empty: number;
  failed: number;
  filtered: number;
}

export interface SourceHealthRow {
  source: SourceProgress["source"];
  label: string;
  shortLabel: string;
  status: SourceStatus;
  state: Exclude<SourceHealthState, "filtered"> | null;
  statusLabel: string;
  statusTone: StatusTone;
  statusColor: string;
  metricText: string;
  summaryText: string;
  detailText: string | null;
  tooltipText: string;
  hasFilters: boolean;
  retired: boolean;
  fetchedCount: number;
  retainedCount: number;
  filteredCount: number;
  deduplicatedCount: number;
}

export interface SourceHealthView {
  rows: SourceHealthRow[];
  chartRows: SourceHealthRow[];
  counts: SourceHealthCounts;
  summaryText: string;
}

export type SourceHealthSource = Pick<
  SourceProgress,
  | "source"
  | "status"
  | "fetched_count"
  | "quality_retained_count"
  | "deduplicated_count"
  | "filtered_count"
  | "filter_reasons"
  | "elapsed_ms"
  | "retryable"
  | "error"
  | "error_code"
  | "retired"
> & {
  elapsed_seconds?: number | null;
};

export function buildSourceHealthView(
  progress: readonly SourceHealthSource[],
): SourceHealthView {
  const rows = progress.map(buildSourceHealthRow);
  const activeRows = rows.filter((row) => !row.retired);
  const counts = activeRows.reduce<SourceHealthCounts>(
    (current, row) => {
      if (row.state === "success") {
        current.completed += 1;
      } else if (row.state === "empty") {
        current.empty += 1;
      } else if (row.state === "failed") {
        current.failed += 1;
      }
      if (row.hasFilters) {
        current.filtered += 1;
      }
      return current;
    },
    { completed: 0, empty: 0, failed: 0, filtered: 0 },
  );

  return {
    rows,
    chartRows: activeRows
      .filter(
        (
          row,
        ): row is SourceHealthRow & {
          state: Exclude<SourceHealthState, "filtered">;
        } => row.state !== null,
      )
      .map((row) => ({
        ...row,
      })),
    counts,
    summaryText:
      `${counts.completed} 个来源已完成 · ` +
      `${counts.empty} 个空结果 · ` +
      `${counts.failed} 个来源失败`,
  };
}

function buildSourceHealthRow(
  source: SourceHealthSource,
): SourceHealthRow {
  const definition = getSourceDefinition(source.source);
  const retired = Boolean(
    source.retired || isRetiredSource(source.source),
  );
  const state = sourceHealthState(source.status);
  const statusLabel = sourceStatusLabelForRow(source, retired, state);
  const statusTone = retired
    ? "neutral"
    : source.error_code === "rate_limited"
      ? "warning"
      : source.error_code === "network_restricted"
        ? "danger"
        : state
          ? SOURCE_HEALTH_STATE_STYLES[state].tone
          : sourceStatusTone(source.status);
  const statusColor = state
    ? SOURCE_HEALTH_STATE_STYLES[state].color
    : CHART_COLORS.inkMuted;
  const metricText = sourceMetricText(source, retired);
  const summaryText = sourceSummaryText(
    definition.label,
    source,
    statusLabel,
    retired,
  );
  const detailText = sourceDetailText(source, retired);

  return {
    source: source.source,
    label: definition.label,
    shortLabel: definition.shortLabel,
    status: source.status,
    state,
    statusLabel,
    statusTone,
    statusColor,
    metricText,
    summaryText,
    detailText,
    tooltipText: detailText
      ? `${summaryText}。${detailText}`
      : summaryText,
    hasFilters: source.filtered_count > 0,
    retired,
    fetchedCount: source.fetched_count,
    retainedCount: source.quality_retained_count,
    filteredCount: source.filtered_count,
    deduplicatedCount: source.deduplicated_count,
  };
}

function sourceHealthState(
  status: SourceStatus,
): Exclude<SourceHealthState, "filtered"> | null {
  if (status === "success") {
    return "success";
  }
  if (status === "empty") {
    return "empty";
  }
  if (
    status === "failed"
    || status === "timed_out"
    || status === "cancelled"
  ) {
    return "failed";
  }
  return null;
}

function sourceStatusLabelForRow(
  source: SourceHealthSource,
  retired: boolean,
  state: Exclude<SourceHealthState, "filtered"> | null,
): string {
  if (retired) {
    return "已停用";
  }
  if (source.error_code === "rate_limited") {
    return "上游限流";
  }
  if (source.error_code === "network_restricted") {
    return "网络受限";
  }
  if (source.status === "cancelled") {
    return "已取消";
  }
  if (source.status === "timed_out") {
    return "已超时";
  }
  if (state) {
    return SOURCE_HEALTH_STATE_STYLES[state].label;
  }
  return sourceStatusLabel(source.status);
}

function sourceMetricText(
  source: SourceHealthSource,
  retired: boolean,
): string {
  if (retired) {
    return "仅保留历史记录，不再请求或重试";
  }
  const counts =
    `抓取 ${source.fetched_count} · ` +
    `质量保留 ${source.quality_retained_count} · ` +
    `质量过滤 ${source.filtered_count} · ` +
    `去重贡献 ${source.deduplicated_count}`;
  if (source.status === "queued") {
    return `等待任务调度 · ${counts}`;
  }
  if (source.status === "running") {
    return `正在等待响应 · ${counts}`;
  }
  return `${counts} · ${formatSourceElapsed(
    source.elapsed_ms,
    source.elapsed_seconds,
  )}`;
}

function sourceSummaryText(
  label: string,
  source: SourceHealthSource,
  statusLabel: string,
  retired: boolean,
): string {
  if (retired) {
    return `${label} 已停用 · 仅保留历史记录`;
  }
  return (
    `${label} ${statusLabel} · ` +
    `抓取 ${source.fetched_count} · ` +
    `保留 ${source.quality_retained_count} · ` +
    `过滤 ${source.filtered_count}` +
    (source.retryable && source.status === "failed"
      ? " · 可重试"
      : "")
  );
}

function sourceDetailText(
  source: SourceHealthSource,
  retired: boolean,
): string | null {
  if (retired) {
    return null;
  }
  if (source.status === "empty") {
    return "未返回可用记录。";
  }
  if (source.status === "cancelled") {
    return "任务已取消；当前结果不包含该来源数据。";
  }
  if (
    source.status === "failed"
    || source.status === "timed_out"
  ) {
    if (source.error_code === "rate_limited") {
      return "稍后可重试；当前结果不包含该来源数据。";
    }
    if (source.error_code === "network_restricted") {
      return "外部网络连接被系统限制；当前结果不包含该来源数据。";
    }
    const error = friendlySourceError(
      source.error,
      source.error_code,
    );
    return `${error}${source.retryable ? "；可重试" : ""}`;
  }
  const reasons = Object.entries(source.filter_reasons ?? {})
    .filter(([, count]) => count > 0)
    .sort(
      ([left], [right]) => left.localeCompare(right),
    )
    .map(([reason, count]) => `${qualityLabel(reason)} ${count}`);
  return reasons.length > 0
    ? `质量过滤原因：${reasons.join("、")}`
    : null;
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

function formatSourceElapsed(
  elapsedMs: number | null,
  elapsedSeconds: number | null | undefined,
): string {
  const milliseconds =
    elapsedMs
    ?? (
      elapsedSeconds === null || elapsedSeconds === undefined
        ? null
        : elapsedSeconds * 1000
    );
  if (milliseconds === null) {
    return "耗时未记录";
  }
  if (milliseconds < 1000) {
    return `${Math.max(1, Math.round(milliseconds))} ms`;
  }
  return formatDuration(milliseconds / 1000);
}

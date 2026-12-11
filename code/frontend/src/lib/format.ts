import type { JobStatus, SourceStatus } from "../types/api";

export type StatusTone =
  | "neutral"
  | "accent"
  | "growth"
  | "warning"
  | "danger"
  | "citation";

export function formatNumber(value: number | null | undefined): string {
  return new Intl.NumberFormat("zh-CN").format(value ?? 0);
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return `${new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 1,
  }).format(value * 100)}%`;
}

export function formatGrowthRate(
  value: number | null | undefined,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "有限增长率不适用";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 1,
  }).format(value * 100)}%`;
}

export function formatDuration(
  seconds: number | null | undefined,
): string {
  if (seconds === null || seconds === undefined || Number.isNaN(seconds)) {
    return "—";
  }
  if (seconds < 1) {
    return "< 1 秒";
  }
  if (seconds < 60) {
    return `${seconds.toFixed(seconds < 10 ? 1 : 0)} 秒`;
  }
  const minutes = Math.floor(seconds / 60);
  const remainder = Math.round(seconds % 60);
  return `${minutes} 分 ${remainder} 秒`;
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatRelativeTime(value: string): string {
  const timestamp = new Date(value).getTime();
  if (Number.isNaN(timestamp)) {
    return "最近";
  }
  const seconds = Math.max(0, Math.round((Date.now() - timestamp) / 1000));
  if (seconds < 60) {
    return "刚刚";
  }
  if (seconds < 3600) {
    return `${Math.floor(seconds / 60)} 分钟前`;
  }
  if (seconds < 86_400) {
    return `${Math.floor(seconds / 3600)} 小时前`;
  }
  if (seconds < 604_800) {
    return `${Math.floor(seconds / 86_400)} 天前`;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    month: "numeric",
    day: "numeric",
  }).format(new Date(timestamp));
}

export function formatFullDateTime(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function stageLabel(stage: string): string {
  const labels: Record<string, string> = {
    queued: "等待调度",
    loading_demo: "载入本地演示数据",
    fetching_sources: "并行检索数据源",
    analyzing: "去重并分析证据",
    serializing: "整理工作台结果",
    completed: "检索完成",
    partial: "检索完成，部分来源失败",
    failed: "检索失败",
    cancelled: "任务已取消",
    timed_out: "任务已超时",
  };
  return labels[stage] ?? stage;
}

export function jobStatusLabel(status: JobStatus): string {
  const labels: Record<JobStatus, string> = {
    queued: "排队中",
    running: "进行中",
    completed: "已完成",
    partial: "部分完成",
    failed: "失败",
    cancelled: "已取消",
    timed_out: "已超时",
  };
  return labels[status];
}

export function sourceStatusLabel(status: SourceStatus): string {
  const labels: Record<SourceStatus, string> = {
    queued: "等待中",
    running: "检索中",
    success: "已完成",
    empty: "无结果",
    failed: "失败",
    cancelled: "已取消",
    timed_out: "已超时",
  };
  return labels[status];
}

export function sourceStatusTone(status: SourceStatus): StatusTone {
  const tones: Record<SourceStatus, StatusTone> = {
    queued: "neutral",
    running: "accent",
    success: "growth",
    empty: "warning",
    failed: "danger",
    cancelled: "neutral",
    timed_out: "danger",
  };
  return tones[status];
}

export function jobStatusTone(status: JobStatus): StatusTone {
  const tones: Record<JobStatus, StatusTone> = {
    queued: "neutral",
    running: "accent",
    completed: "growth",
    partial: "warning",
    failed: "danger",
    cancelled: "neutral",
    timed_out: "danger",
  };
  return tones[status];
}

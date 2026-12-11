import type { CSSProperties } from "react";

import type { SourceStatus } from "../types/api";

export const CHART_COLORS = {
  accent: "#0f766e",
  accentSoft: "#e7f2ef",
  growth: "#2e7d5b",
  warning: "#a36a12",
  danger: "#c24f42",
  citation: "#3d6f9f",
  ink: "#17221d",
  inkMuted: "#53635b",
  line: "#dbe3de",
  lineStrong: "#aebdb4",
  surface: "#fbfcfb",
  surfaceStrong: "#f6f8f7",
} as const;

export const SOURCE_STATUS_COLORS: Record<SourceStatus, string> = {
  queued: CHART_COLORS.inkMuted,
  running: CHART_COLORS.accent,
  success: CHART_COLORS.growth,
  empty: CHART_COLORS.warning,
  failed: CHART_COLORS.danger,
  cancelled: CHART_COLORS.inkMuted,
  timed_out: CHART_COLORS.danger,
};

export const CHART_TOOLTIP_STYLE: CSSProperties = {
  border: `1px solid ${CHART_COLORS.line}`,
  borderRadius: 6,
  background: CHART_COLORS.surface,
  boxShadow: "0 8px 24px rgba(23, 34, 29, 0.10)",
  color: CHART_COLORS.ink,
  fontSize: 12,
  lineHeight: 1.5,
};

export const CHART_AXIS_TICK = {
  fill: CHART_COLORS.inkMuted,
  fontSize: 11,
} as const;

export const CHART_GRID_STROKE = "#e7ece9";

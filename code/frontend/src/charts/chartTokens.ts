import type { CSSProperties } from "react";

import type { TrendCategory } from "../lib/analysis";
import type { SourceStatus } from "../types/api";

export const CHART_COLORS = {
  accent: "#0f766e",
  accentSoft: "#e7f2ef",
  cyan: "#0e7490",
  cyanSoft: "#e3f3f6",
  growth: "#2e7d5b",
  warning: "#a36a12",
  amber: "#b7791f",
  amberSoft: "#fbf2df",
  danger: "#c24f42",
  coralSoft: "#fbebe8",
  citation: "#3d6f9f",
  citationSoft: "#eaf2f8",
  ink: "#17221d",
  inkMuted: "#53635b",
  inkFaint: "#7a8780",
  line: "#dbe3de",
  lineStrong: "#aebdb4",
  edge: "#91a39a",
  edgeStrong: "#657b70",
  surface: "#fbfcfb",
  surfaceStrong: "#f6f8f7",
} as const;

export const KEYWORD_CATEGORY_COLORS: Record<TrendCategory, string> = {
  emerging: CHART_COLORS.citation,
  rising: CHART_COLORS.amber,
  stable: CHART_COLORS.accent,
  declining: CHART_COLORS.danger,
  insufficient: CHART_COLORS.inkFaint,
  unclassified: "#728b82",
};

export const KEYWORD_CATEGORY_LABELS: Record<TrendCategory, string> = {
  emerging: "新兴",
  rising: "上升",
  stable: "稳定",
  declining: "下降",
  insufficient: "数据不足",
  unclassified: "未分类",
};

export const SOURCE_STATUS_COLORS: Record<SourceStatus, string> = {
  queued: CHART_COLORS.inkMuted,
  running: CHART_COLORS.accent,
  success: CHART_COLORS.growth,
  empty: CHART_COLORS.warning,
  failed: CHART_COLORS.danger,
  cancelled: CHART_COLORS.inkMuted,
  timed_out: CHART_COLORS.danger,
};

export const SOURCE_FILTER_COLOR = CHART_COLORS.amber;

export const CHART_TOOLTIP_STYLE: CSSProperties = {
  border: `1px solid ${CHART_COLORS.line}`,
  borderRadius: 6,
  background: CHART_COLORS.surface,
  boxShadow: "0 10px 28px rgba(23, 34, 29, 0.12)",
  color: CHART_COLORS.ink,
  fontSize: 12,
  lineHeight: 1.5,
};

export const CHART_AXIS_TICK = {
  fill: CHART_COLORS.inkMuted,
  fontSize: 11,
} as const;

export const CHART_GRID_STROKE = "#e7ece9";

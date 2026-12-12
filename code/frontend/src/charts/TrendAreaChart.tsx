import { useId } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceDot,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { TrendSeriesPoint } from "../lib/analysis";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
} from "./chartTokens";

interface TrendAreaChartProps {
  data: TrendSeriesPoint[];
}

export function TrendAreaChart({ data }: TrendAreaChartProps) {
  const gradientId = `trend-fill-${useId().replace(/:/g, "")}`;
  const latest = [...data]
    .reverse()
    .find((point) => point.paperCount !== null);

  return (
    <div
      className="h-[280px] w-full sm:h-[320px]"
      role="img"
      aria-label="年度去重论文数量面积图，缺失年份保持断点"
    >
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart
          data={data}
          margin={{ top: 12, right: 18, bottom: 4, left: 0 }}
        >
          <defs>
            <linearGradient
              id={gradientId}
              x1="0"
              y1="0"
              x2="0"
              y2="1"
            >
              <stop
                offset="0%"
                stopColor={CHART_COLORS.accent}
                stopOpacity={0.34}
              />
              <stop
                offset="76%"
                stopColor={CHART_COLORS.cyan}
                stopOpacity={0.08}
              />
              <stop
                offset="100%"
                stopColor={CHART_COLORS.cyan}
                stopOpacity={0}
              />
            </linearGradient>
          </defs>
          <CartesianGrid
            stroke={CHART_GRID_STROKE}
            vertical={false}
            strokeDasharray="3 5"
          />
          <XAxis
            dataKey="year"
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={{ stroke: CHART_COLORS.line }}
            tickMargin={10}
            minTickGap={18}
          />
          <YAxis
            allowDecimals={false}
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={{ stroke: CHART_COLORS.line }}
            width={38}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            cursor={{ stroke: CHART_COLORS.line, strokeWidth: 1 }}
            labelFormatter={(label) => `${label} 年`}
            formatter={(value) => [`${value} 篇`, "去重论文"]}
          />
          <Area
            type="monotone"
            dataKey="paperCount"
            name="去重论文"
            unit="篇"
            stroke={CHART_COLORS.accent}
            strokeWidth={2.4}
            fill={`url(#${gradientId})`}
            fillOpacity={1}
            connectNulls={false}
            dot={{
              r: 3.2,
              fill: CHART_COLORS.surface,
              stroke: CHART_COLORS.accent,
              strokeWidth: 2,
            }}
            activeDot={{
              r: 5,
              fill: CHART_COLORS.accent,
              stroke: CHART_COLORS.surface,
              strokeWidth: 2,
            }}
            isAnimationActive={false}
          />
          {latest?.paperCount !== null && latest ? (
            <ReferenceDot
              x={latest.year}
              y={latest.paperCount}
              r={4.5}
              fill={CHART_COLORS.amber}
              stroke={CHART_COLORS.surface}
              strokeWidth={2}
              label={{
                value: "最新",
                position: "top",
                fill: CHART_COLORS.warning,
                fontSize: 10,
              }}
            />
          ) : null}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

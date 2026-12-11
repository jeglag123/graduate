import {
  Area,
  AreaChart,
  CartesianGrid,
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
          <CartesianGrid
            stroke={CHART_GRID_STROKE}
            vertical={false}
          />
          <XAxis
            dataKey="year"
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={{ stroke: CHART_COLORS.line }}
            tickMargin={10}
          />
          <YAxis
            allowDecimals={false}
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={false}
            width={38}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            cursor={{ stroke: CHART_COLORS.line, strokeWidth: 1 }}
            labelFormatter={(label) => `${label} 年`}
          />
          <Area
            type="monotone"
            dataKey="paperCount"
            name="去重论文"
            unit="篇"
            stroke={CHART_COLORS.accent}
            strokeWidth={2}
            fill={CHART_COLORS.accentSoft}
            fillOpacity={0.85}
            connectNulls={false}
            dot={{ r: 3, fill: CHART_COLORS.surface, strokeWidth: 2 }}
            activeDot={{ r: 4 }}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

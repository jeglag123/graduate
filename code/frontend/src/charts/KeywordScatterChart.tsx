import {
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

import type { KeywordMetric } from "../lib/analysis";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
} from "./chartTokens";

interface KeywordScatterChartProps {
  data: KeywordMetric[];
}

export function KeywordScatterChart({
  data,
}: KeywordScatterChartProps) {
  return (
    <div
      className="h-[290px] w-full"
      role="img"
      aria-label="关键词年度频次与图中心性散点图"
    >
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 12, right: 22, bottom: 16, left: 0 }}>
          <CartesianGrid stroke={CHART_GRID_STROKE} />
          <XAxis
            type="number"
            dataKey="frequency"
            name="年度频次"
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={{ stroke: CHART_COLORS.line }}
            label={{
              value: "年度频次",
              position: "insideBottom",
              offset: -10,
              fill: CHART_COLORS.inkMuted,
              fontSize: 11,
            }}
          />
          <YAxis
            type="number"
            dataKey="centrality"
            name="度中心性"
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={false}
            width={42}
          />
          <ZAxis
            type="number"
            dataKey="paperCount"
            range={[55, 330]}
            name="覆盖论文"
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            cursor={{ strokeDasharray: "3 3", stroke: CHART_COLORS.line }}
          />
          <Scatter
            name="关键词"
            data={data}
            fill={CHART_COLORS.accent}
            fillOpacity={0.72}
            isAnimationActive={false}
          />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}

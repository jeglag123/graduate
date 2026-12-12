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

import {
  TREND_CATEGORY_LABELS,
  type KeywordMetric,
  type TrendCategory,
} from "../lib/analysis";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
  KEYWORD_CATEGORY_COLORS,
} from "./chartTokens";

interface KeywordScatterChartProps {
  data: KeywordMetric[];
}

export function KeywordScatterChart({
  data,
}: KeywordScatterChartProps) {
  const categories = (
    [
      "emerging",
      "rising",
      "stable",
      "declining",
      "insufficient",
      "unclassified",
    ] as const
  ).filter((category) =>
    data.some((item) => item.category === category),
  );

  return (
    <div className="min-w-0">
      <div
        className="h-[290px] w-full"
        role="img"
        aria-label="关键词年度频次、中心性与覆盖论文气泡图"
      >
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 12, right: 22, bottom: 18, left: 0 }}>
            <CartesianGrid
              stroke={CHART_GRID_STROKE}
              strokeDasharray="3 5"
            />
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
                offset: -12,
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
              axisLine={{ stroke: CHART_COLORS.line }}
              width={42}
            />
            <ZAxis
              type="number"
              dataKey="paperCount"
              range={[60, 340]}
              name="覆盖论文"
            />
            <Tooltip
              content={({ active, payload }) => {
                const item = payload?.[0]?.payload as
                  | KeywordMetric
                  | undefined;
                if (!active || !item) {
                  return null;
                }
                return (
                  <div style={CHART_TOOLTIP_STYLE} className="px-3 py-2">
                    <p className="font-semibold">{item.term}</p>
                    <p className="mt-1 text-ink-muted">
                      {TREND_CATEGORY_LABELS[item.category]} · 频次{" "}
                      {item.frequency} · 中心性 {item.centrality.toFixed(3)}
                    </p>
                    <p className="text-ink-faint">
                      覆盖 {item.paperCount} 篇 · 窗口{" "}
                      {item.comparisonWindow}
                    </p>
                  </div>
                );
              }}
              cursor={{
                strokeDasharray: "3 3",
                stroke: CHART_COLORS.lineStrong,
              }}
            />
            {categories.map((category) => (
              <Scatter
                key={category}
                name={TREND_CATEGORY_LABELS[category]}
                data={data.filter((item) => item.category === category)}
                fill={KEYWORD_CATEGORY_COLORS[category]}
                fillOpacity={0.78}
                stroke={CHART_COLORS.surface}
                strokeWidth={1.5}
                isAnimationActive={false}
              />
            ))}
          </ScatterChart>
        </ResponsiveContainer>
      </div>
      <ul
        className="mt-1 flex flex-wrap gap-x-3 gap-y-1.5 px-2 text-[10px] text-ink-muted"
        aria-label="关键词趋势分类图例"
      >
        {categories.map((category) => (
          <li key={category} className="inline-flex items-center gap-1.5">
            <span
              className="h-2 w-2 rounded-full"
              style={{
                backgroundColor: KEYWORD_CATEGORY_COLORS[
                  category as TrendCategory
                ],
              }}
              aria-hidden="true"
            />
            {TREND_CATEGORY_LABELS[category]}
          </li>
        ))}
      </ul>
    </div>
  );
}

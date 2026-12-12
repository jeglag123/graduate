import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  sourceStatusLabel,
} from "../lib/format";
import { getSourceDefinition } from "../lib/sources";
import type { SourceProgress } from "../types/api";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
  SOURCE_STATUS_COLORS,
} from "./chartTokens";

interface SourceHealthBarChartProps {
  rows: SourceProgress[];
}

export function SourceHealthBarChart({
  rows,
}: SourceHealthBarChartProps) {
  const data = rows.map((row) => ({
    ...row,
    label: getSourceDefinition(row.source).shortLabel,
  }));

  return (
    <div className="mt-4 border-t border-line pt-4">
      <div
        className="h-[174px] w-full"
        role="img"
        aria-label="各数据来源保留与质量过滤论文数，颜色区分成功、空结果与失败"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 2, right: 22, bottom: 2, left: 0 }}
          >
            <CartesianGrid
              horizontal={false}
              stroke={CHART_GRID_STROKE}
            />
            <XAxis
              type="number"
              allowDecimals={false}
              tick={CHART_AXIS_TICK}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              type="category"
              dataKey="label"
              width={68}
              tick={CHART_AXIS_TICK}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              contentStyle={CHART_TOOLTIP_STYLE}
              cursor={{ fill: CHART_COLORS.surfaceStrong }}
            />
            <Bar
              dataKey="paper_count"
              name="保留数"
              unit="篇"
              minPointSize={3}
              radius={[0, 3, 3, 0]}
              isAnimationActive={false}
            >
              {data.map((row) => (
                <Cell
                  key={row.source}
                  fill={SOURCE_STATUS_COLORS[row.status]}
                />
              ))}
              <LabelList
                dataKey="paper_count"
                position="right"
                fill={CHART_COLORS.inkMuted}
                fontSize={11}
              />
            </Bar>
            <Bar
              dataKey="filtered_count"
              name="过滤数"
              unit="篇"
              fill={CHART_COLORS.warning}
              radius={[0, 3, 3, 0]}
              isAnimationActive={false}
            >
              <LabelList
                dataKey="filtered_count"
                position="right"
                fill={CHART_COLORS.inkMuted}
                fontSize={11}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul
        className="mt-2 flex flex-wrap gap-x-3 gap-y-1.5 text-[10px] leading-4 text-ink-muted"
        aria-label="来源状态图例"
      >
        {data.map((row) => (
          <li key={row.source} className="inline-flex items-center gap-1.5">
            <span
              className="h-1.5 w-1.5 rounded-[2px]"
              style={{
                backgroundColor: SOURCE_STATUS_COLORS[row.status],
              }}
              aria-hidden="true"
            />
            {row.label} · {sourceStatusLabel(row.status)} · 保留{" "}
            {row.retained_count} · 过滤 {row.filtered_count}
          </li>
        ))}
      </ul>
    </div>
  );
}

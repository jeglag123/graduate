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

import { sourceStatusLabel } from "../lib/format";
import { getSourceDefinition } from "../lib/sources";
import type { SourceProgress } from "../types/api";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
  SOURCE_FILTER_COLOR,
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
    statusLabel: sourceStatusLabel(row.status),
  }));
  const statusLegend = [
    { label: "成功", color: SOURCE_STATUS_COLORS.success },
    { label: "空结果", color: SOURCE_STATUS_COLORS.empty },
    { label: "失败", color: SOURCE_STATUS_COLORS.failed },
    { label: "过滤", color: SOURCE_FILTER_COLOR },
  ];

  return (
    <div className="mt-4 border-t border-line pt-4">
      <div
        className="h-[174px] w-full"
        role="img"
        aria-label="各数据来源保留与质量过滤论文数，状态色区分成功、空结果、失败与过滤"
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
              strokeDasharray="3 5"
            />
            <XAxis
              type="number"
              allowDecimals={false}
              tick={CHART_AXIS_TICK}
              tickLine={false}
              axisLine={{ stroke: CHART_COLORS.line }}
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
              dataKey="quality_retained_count"
              name="质量保留"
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
                dataKey="quality_retained_count"
                position="right"
                fill={CHART_COLORS.inkMuted}
                fontSize={11}
              />
            </Bar>
            <Bar
              dataKey="filtered_count"
              name="质量过滤"
              unit="篇"
              fill={SOURCE_FILTER_COLOR}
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
        className="mt-2 flex flex-wrap gap-x-3 gap-y-1.5 px-2 text-[10px] leading-4 text-ink-muted"
        aria-label="来源状态图例"
      >
        {statusLegend.map((item) => (
          <li key={item.label} className="inline-flex items-center gap-1.5">
            <span
              className="h-1.5 w-1.5 rounded-[2px]"
              style={{ backgroundColor: item.color }}
              aria-hidden="true"
            />
            {item.label}
          </li>
        ))}
      </ul>
      <ul className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1.5 px-2 text-[10px] leading-4 text-ink-muted">
        {data.map((row) => (
          <li key={row.source} className="min-w-0">
            <span className="font-medium text-ink">{row.label}</span>
            <span className="ml-1">
              {row.statusLabel} · {row.quality_retained_count} /{" "}
              {row.filtered_count}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

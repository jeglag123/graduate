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
  SOURCE_HEALTH_STATE_STYLES,
  sourceHealthLegend,
  type SourceHealthRow,
} from "../lib/sourceHealth";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
} from "./chartTokens";


interface SourceHealthBarChartProps {
  rows: SourceHealthRow[];
}

interface SourceHealthTooltipProps {
  active?: boolean;
  payload?: Array<{ payload?: SourceHealthRow }>;
}

export function SourceHealthBarChart({
  rows,
}: SourceHealthBarChartProps) {
  const data = rows.map((row) => ({
    ...row,
    label: row.shortLabel,
    retainedCount: row.retainedCount,
    filteredCount: row.filteredCount,
  }));

  return (
    <div
      className="mt-4 border-t border-line pt-4"
      data-source-health-chart
    >
      <div
        className="h-[168px] w-full"
        role="img"
        aria-label="各数据来源质量保留与质量过滤论文数；保留段颜色表示成功、空结果或失败，蓝色段表示质量过滤"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 2, right: 24, bottom: 2, left: 0 }}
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
              width={62}
              tick={CHART_AXIS_TICK}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              content={<SourceHealthTooltip />}
              cursor={{ fill: CHART_COLORS.surfaceStrong }}
            />
            <Bar
              dataKey="retainedCount"
              name="质量保留"
              unit="篇"
              stackId="composition"
              minPointSize={3}
              isAnimationActive={false}
            >
              {data.map((row) => (
                <Cell
                  key={`${row.source}-retained`}
                  fill={row.statusColor}
                />
              ))}
              <LabelList
                dataKey="retainedCount"
                position="center"
                fill="#ffffff"
                fontSize={10}
              />
            </Bar>
            <Bar
              dataKey="filteredCount"
              name="质量过滤"
              unit="篇"
              stackId="composition"
              fill={SOURCE_HEALTH_STATE_STYLES.filtered.color}
              isAnimationActive={false}
            >
              <LabelList
                dataKey="filteredCount"
                position="center"
                fill="#ffffff"
                fontSize={10}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul
        className="mt-2 flex flex-wrap gap-x-3 gap-y-1.5 px-2 text-[10px] leading-4 text-ink-muted"
        aria-label="来源状态图例"
      >
        {sourceHealthLegend.map((item) => (
          <li
            key={item.state}
            className="inline-flex items-center gap-1.5"
          >
            <span
              className="h-1.5 w-1.5 rounded-[2px]"
              style={{ backgroundColor: item.color }}
              aria-hidden="true"
            />
            {item.label}
          </li>
        ))}
      </ul>
    </div>
  );
}

function SourceHealthTooltip({
  active,
  payload,
}: SourceHealthTooltipProps) {
  const row = payload?.[0]?.payload;
  if (!active || !row) {
    return null;
  }
  return (
    <div style={CHART_TOOLTIP_STYLE} className="max-w-[260px]">
      <p className="font-semibold text-ink">{row.summaryText}</p>
      <p className="mt-1 text-ink-muted">{row.metricText}</p>
      {row.detailText ? (
        <p className="mt-1 text-ink-muted">{row.detailText}</p>
      ) : null}
    </div>
  );
}

import { CalendarRange } from "lucide-react";

import { ChartFrame } from "../../charts/ChartFrame";
import { TrendAreaChart } from "../../charts/TrendAreaChart";
import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import {
  buildTrendSeries,
  TREND_CATEGORY_LABELS,
  type TrendCategory,
  type TrendSeriesPoint,
} from "../../lib/analysis";
import { buildTrendCsv, csvFileName } from "../../lib/csv";
import {
  formatGrowthRate,
  formatNumber,
} from "../../lib/format";
import type { SearchResult } from "../../types/api";

interface TrendsViewProps {
  result: SearchResult;
  jobId?: string;
}

const EVIDENCE_GROUPS: Array<{
  category: Exclude<TrendCategory, "insufficient" | "unclassified">;
  description: string;
}> = [
  {
    category: "emerging",
    description: "最新观测窗口首次出现，基期为 0；有限增长率不适用。",
  },
  {
    category: "rising",
    description: "最新比较窗口增长超过稳定带。",
  },
  {
    category: "stable",
    description: "增长落在配置的稳定带内。",
  },
  {
    category: "declining",
    description: "最新比较窗口负增长超过稳定带。",
  },
];

export function TrendsView({ result, jobId }: TrendsViewProps) {
  const series = buildTrendSeries(
    result.trend,
    result.query.start_year,
    result.query.end_year,
  );
  const observedYears = result.trend.papers_by_year.length;
  const missingYears = series.filter(
    (item) => item.paperCount === null,
  ).length;

  return (
    <div className="space-y-5">
      <ChartFrame
        title="年度论文趋势"
        description={`按去重后论文年份统计；缺失年份保留为断点，不按 0 补齐。当前观测 ${formatNumber(observedYears)} 个年份，缺失 ${formatNumber(missingYears)} 个年份。`}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex min-h-10 items-center gap-1.5 rounded-[6px] border border-line bg-surface-strong px-2.5 text-[11px] text-ink-muted">
              <CalendarRange
                size={13}
                strokeWidth={1.8}
                aria-hidden="true"
              />
              {result.query.start_year}–{result.query.end_year}
            </span>
            {jobId ? (
              <CsvDownloadButton
                content={buildTrendCsv(series)}
                filename={csvFileName(
                  jobId,
                  result.query.topic,
                  "trends",
                )}
                label="趋势"
              />
            ) : null}
          </div>
        }
        isEmpty={observedYears === 0}
        emptyTitle="没有可绘制的年度数据"
        emptyMessage="当前结果缺少有效年份，系统不会把缺失年份当作 0。"
      >
        <TrendAreaChart data={series} />
        <TrendYearTable data={series} />
      </ChartFrame>

      <section
        className="workspace-panel overflow-hidden"
        aria-labelledby="trend-evidence-heading"
      >
        <div className="border-b border-line px-5 py-4 sm:px-6">
          <h2
            id="trend-evidence-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            趋势证据分类
          </h2>
          <p className="mt-1 max-w-[74ch] text-sm leading-6 text-ink-muted">
            分类来自后端透明阈值与比较窗口；点击“关键词”视图可查看每个词的中心性和共现关系。
          </p>
        </div>
        <div className="grid lg:grid-cols-4">
          {EVIDENCE_GROUPS.map((group, index) => {
            const terms = keywordsForCategory(result, group.category);
            return (
              <section
                key={group.category}
                className={[
                  "min-w-0 px-5 py-5 sm:px-6",
                  index > 0 ? "border-t border-line lg:border-l lg:border-t-0" : "",
                ].join(" ")}
                aria-labelledby={`trend-evidence-${group.category}`}
              >
                <div className="flex items-baseline justify-between gap-3">
                  <h3
                    id={`trend-evidence-${group.category}`}
                    className="text-sm font-semibold text-ink"
                  >
                    {TREND_CATEGORY_LABELS[group.category]}
                  </h3>
                  <span className="text-[11px] tabular-nums text-ink-faint">
                    {formatNumber(terms.length)} 个
                  </span>
                </div>
                <p className="mt-1 text-[11px] leading-5 text-ink-muted">
                  {group.description}
                </p>
                {terms.length === 0 ? (
                  <p className="mt-3 text-xs leading-5 text-ink-faint">
                    当前窗口没有此类关键词。
                  </p>
                ) : (
                  <ul className="mt-3 space-y-2.5">
                    {terms.slice(0, 8).map((term) => (
                      <li key={term}>
                        <div className="flex items-start justify-between gap-2">
                          <span className="min-w-0 break-words text-xs font-medium leading-5 text-ink">
                            {term}
                          </span>
                          <span className="shrink-0 text-[10px] tabular-nums text-ink-muted">
                            {formatGrowthRate(
                              result.trend.growth_rates[term],
                            )}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[10px] text-ink-faint">
                          比较窗口{" "}
                          {comparisonWindow(result, term)}
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}
        </div>
      </section>
    </div>
  );
}

function TrendYearTable({ data }: { data: TrendSeriesPoint[] }) {
  return (
    <table className="sr-only">
      <caption>年度论文数</caption>
      <thead>
        <tr>
          <th scope="col">年份</th>
          <th scope="col">论文数</th>
        </tr>
      </thead>
      <tbody>
        {data.map((item) => (
          <tr key={item.year}>
            <th scope="row">{item.year}</th>
            <td>{item.paperCount ?? "缺失"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function keywordsForCategory(
  result: SearchResult,
  category: Exclude<TrendCategory, "insufficient" | "unclassified">,
): string[] {
  const mapping = {
    emerging: result.trend.emerging_keywords,
    rising: result.trend.rising_keywords,
    stable: result.trend.stable_keywords,
    declining: result.trend.declining_keywords,
  };
  return mapping[category];
}

function comparisonWindow(
  result: SearchResult,
  term: string,
): string {
  const window = result.trend.comparison_windows.find(
    (item) => item.term === term,
  );
  return window
    ? `${window.start_year}-${window.end_year}`
    : "未记录";
}

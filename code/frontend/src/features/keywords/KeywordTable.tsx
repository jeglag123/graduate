import {
  TREND_CATEGORY_LABELS,
  type KeywordMetric,
} from "../../lib/analysis";
import { PaginationFooter } from "../../components/ui/PaginationFooter";
import { useVisibleItems } from "../../hooks/useVisibleItems";
import { formatNumber } from "../../lib/format";
import { pageSlice } from "../../lib/pagination";
import { KEYWORD_CATEGORY_COLORS } from "../../charts/chartTokens";

export function KeywordTable({ metrics }: { metrics: KeywordMetric[] }) {
  const pagination = useVisibleItems(
    metrics.length,
    30,
    metrics.map((metric) => metric.term).join("|"),
  );
  const visibleMetrics = pageSlice(metrics, pagination.visibleCount);

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="keyword-table-heading"
    >
      <div className="border-b border-line px-5 py-4 sm:px-6">
        <h2
          id="keyword-table-heading"
          className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
        >
          关键词数据表
        </h2>
        <p className="mt-1 text-sm leading-6 text-ink-muted">
          图表的可访问表格替代。移动端使用逐条列表，不要求横向滚动。
        </p>
      </div>
      {metrics.length === 0 ? (
        <p className="px-5 py-8 text-center text-xs text-ink-muted sm:px-6">
          当前筛选没有关键词记录。
        </p>
      ) : (
        <>
          <div className="hidden overflow-x-auto lg:block">
            <table className="w-full text-left text-xs">
              <caption className="sr-only">
                关键词频次、中心性、趋势分类与比较窗口
              </caption>
              <thead className="border-b border-line bg-surface-strong text-ink-muted">
                <tr>
                  <th className="px-5 py-2.5 font-medium sm:px-6">关键词</th>
                  <th className="px-3 py-2.5 font-medium">年度频次</th>
                  <th className="px-3 py-2.5 font-medium">连接度</th>
                  <th className="px-3 py-2.5 font-medium">中心性</th>
                  <th className="px-3 py-2.5 font-medium">趋势</th>
                  <th className="px-5 py-2.5 font-medium sm:px-6">窗口</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {visibleMetrics.map((metric) => (
                  <tr key={metric.term}>
                    <th
                      scope="row"
                      className="max-w-[260px] break-words px-5 py-3 font-medium text-ink sm:px-6"
                    >
                      {metric.term}
                    </th>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {formatNumber(metric.frequency)}
                    </td>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {formatNumber(metric.degree)}
                    </td>
                    <td className="px-3 py-3 tabular-nums text-ink-muted">
                      {metric.centrality.toFixed(3)}
                    </td>
                    <td className="px-3 py-3 text-ink-muted">
                      <span className="inline-flex items-center gap-1.5">
                        <span
                          className="h-1.5 w-1.5 rounded-full"
                          style={{
                            backgroundColor:
                              KEYWORD_CATEGORY_COLORS[metric.category],
                          }}
                          aria-hidden="true"
                        />
                        {TREND_CATEGORY_LABELS[metric.category]}
                      </span>
                    </td>
                    <td className="px-5 py-3 tabular-nums text-ink-muted sm:px-6">
                      {metric.comparisonWindow}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="divide-y divide-line lg:hidden">
            {visibleMetrics.map((metric) => (
              <li key={metric.term} className="px-5 py-3">
                <div className="flex items-start justify-between gap-3">
                  <p className="break-words text-xs font-semibold text-ink">
                    {metric.term}
                  </p>
                  <span className="inline-flex shrink-0 items-center gap-1 text-[10px] text-ink-muted">
                    <span
                      className="h-1.5 w-1.5 rounded-full"
                      style={{
                        backgroundColor:
                          KEYWORD_CATEGORY_COLORS[metric.category],
                      }}
                      aria-hidden="true"
                    />
                    {TREND_CATEGORY_LABELS[metric.category]}
                  </span>
                </div>
                <p className="mt-1 text-[11px] leading-5 text-ink-muted">
                  频次 {metric.frequency} · 连接度 {metric.degree} · 中心性{" "}
                  {metric.centrality.toFixed(3)} · 窗口{" "}
                  {metric.comparisonWindow}
                </p>
              </li>
            ))}
          </ul>
          <PaginationFooter
            visibleCount={pagination.visibleCount}
            totalCount={metrics.length}
            pageSize={30}
            onShowMore={pagination.showMore}
          />
        </>
      )}
    </section>
  );
}

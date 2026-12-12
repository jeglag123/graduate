import { useMemo } from "react";
import {
  ArrowUpRight,
  CircleHelp,
  Lightbulb,
  Quote,
} from "lucide-react";

import {
  buildTopicComponents,
  representativePapers,
} from "../../lib/analysis";
import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import { buildTopicCsv, csvFileName } from "../../lib/csv";
import { formatNumber, formatPercent } from "../../lib/format";
import { indexPapers } from "../../lib/paperCollection";
import { paperCitationContext } from "../../lib/paperMetadata";
import type {
  Paper,
  SearchResult,
  Suggestion,
} from "../../types/api";

interface TopicsViewProps {
  result: SearchResult;
  jobId?: string;
  onSelectPaper: (paper: Paper) => void;
}

export function TopicsView({
  result,
  jobId,
  onSelectPaper,
}: TopicsViewProps) {
  const paperIndex = useMemo(
    () => indexPapers(result.papers),
    [result.papers],
  );

  if (result.suggestions.length === 0) {
    return (
      <section className="workspace-panel overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-line px-5 py-5 sm:flex-row sm:items-start sm:justify-between sm:px-6">
          <div>
            <h2 className="text-[17px] font-semibold tracking-[-0.015em] text-ink">
              选题线索
            </h2>
            <p className="mt-1 max-w-[72ch] text-sm leading-6 text-ink-muted">
              当前数据还不足以生成可解释线索。系统会保留具体缺口，不用空泛建议填充结果。
            </p>
          </div>
          {jobId ? (
            <CsvDownloadButton
              content={buildTopicCsv(result.suggestions)}
              filename={csvFileName(
                jobId,
                result.query.topic,
                "topics",
              )}
              label="选题"
            />
          ) : null}
        </div>
        <div className="px-5 py-8 sm:px-6">
          <CircleHelp
            size={25}
            strokeWidth={1.6}
            className="text-ink-faint"
            aria-hidden="true"
          />
          <h3 className="mt-3 text-sm font-semibold text-ink">
            暂无候选选题线索
          </h3>
          <ul className="mt-3 space-y-2 text-xs leading-5 text-ink-muted">
            {result.diagnostics.readiness_messages.map((message) => (
              <li key={message}>{message}</li>
            ))}
            {result.diagnostics.readiness_messages.length === 0 ? (
              <li>可以扩大年份范围、增加来源或提高返回上限后重试。</li>
            ) : null}
          </ul>
        </div>
      </section>
    );
  }

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="topics-view-heading"
    >
      <div className="flex flex-col gap-3 border-b border-line px-5 py-5 sm:flex-row sm:items-start sm:justify-between sm:px-6">
        <div>
          <h2
            id="topics-view-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            选题线索
          </h2>
          <p className="mt-1 max-w-[76ch] text-sm leading-6 text-ink-muted">
            线索强度由频次、增长、关键词图中心性和引用支持按固定权重组合。它是启发式排序分数，不替代原文阅读与领域判断。
          </p>
        </div>
        {jobId ? (
          <CsvDownloadButton
            content={buildTopicCsv(result.suggestions)}
            filename={csvFileName(
              jobId,
              result.query.topic,
              "topics",
            )}
            label="选题"
          />
        ) : null}
      </div>
      <div className="divide-y divide-line">
        {result.suggestions.map((suggestion, index) => (
          <SuggestionItem
            key={suggestion.title}
            suggestion={suggestion}
            index={index}
            papers={representativePapers(suggestion, paperIndex)}
            onSelectPaper={onSelectPaper}
          />
        ))}
      </div>
    </section>
  );
}

function SuggestionItem({
  suggestion,
  index,
  papers,
  onSelectPaper,
}: {
  suggestion: Suggestion;
  index: number;
  papers: Paper[];
  onSelectPaper: (paper: Paper) => void;
}) {
  const components = buildTopicComponents(suggestion);
  return (
    <article className="grid gap-5 px-5 py-5 sm:px-6 lg:grid-cols-[minmax(0,1.15fr)_minmax(280px,0.85fr)]">
      <div className="min-w-0">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-[6px] bg-accent-soft text-accent-strong">
            <Lightbulb size={16} strokeWidth={1.8} aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-medium tabular-nums text-ink-faint">
                线索 {index + 1}
              </span>
              <span className="rounded-[5px] border border-line bg-surface-strong px-1.5 py-0.5 text-[10px] text-ink-muted">
                启发式
              </span>
            </div>
            <h3 className="mt-1 break-words text-[17px] font-semibold leading-6 text-ink">
              {suggestion.title}
            </h3>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-1.5">
          {suggestion.keywords.map((keyword) => (
            <span
              key={keyword}
              className="rounded-[5px] border border-line bg-surface px-2 py-1 text-[11px] text-ink-muted"
            >
              {keyword}
            </span>
          ))}
        </div>

        <p className="mt-4 text-sm leading-6 text-ink-muted">
          {suggestion.trend_evidence}
        </p>

        <div className="mt-4 border-t border-line pt-3">
          <h4 className="text-xs font-semibold text-ink">代表论文</h4>
          {papers.length === 0 ? (
            <p className="mt-2 text-xs text-ink-muted">
              代表论文未匹配到当前结果集。
            </p>
          ) : (
            <ul className="mt-2 space-y-2">
              {papers.map((paper) => {
                const context = paperCitationContext(paper, 2);
                return (
                  <li key={paper.paper_id}>
                    <button
                      type="button"
                      onClick={() => onSelectPaper(paper)}
                      className="group flex min-h-10 w-full items-start justify-between gap-3 rounded-[5px] py-1 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
                    >
                      <span className="min-w-0">
                        <span className="block break-words text-xs font-medium leading-5 text-ink group-hover:text-accent-strong">
                          {paper.title}
                        </span>
                        {context ? (
                          <span className="mt-0.5 block text-[10px] leading-4 text-ink-faint">
                            {context}
                          </span>
                        ) : null}
                      </span>
                      <span className="inline-flex shrink-0 items-center gap-1 text-[10px] tabular-nums text-ink-muted">
                        <Quote
                          size={11}
                          strokeWidth={1.8}
                          aria-hidden="true"
                        />
                        {formatNumber(paper.citation_count)}
                        <ArrowUpRight
                          size={11}
                          strokeWidth={1.8}
                          aria-hidden="true"
                        />
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>

      <div className="min-w-0 lg:border-l lg:border-line lg:pl-5">
        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="text-xs font-medium text-ink-muted">线索强度</p>
            <p className="mt-1 text-[28px] font-semibold leading-none tabular-nums tracking-[-0.025em] text-ink">
              {formatPercent(suggestion.confidence)}
            </p>
          </div>
          <span className="text-[10px] text-ink-faint">固定权重组合</span>
        </div>
        <dl className="mt-4 space-y-3">
          {components.map((component) => (
            <div key={component.key}>
              <div className="flex items-center justify-between gap-3 text-[11px]">
                <dt className="text-ink-muted">
                  {component.label} · 权重{" "}
                  {formatPercent(component.weight)}
                </dt>
                <dd className="tabular-nums text-ink">
                  贡献 {formatPercent(component.contribution)}
                </dd>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-[3px] bg-line">
                <div
                  className="h-full rounded-[3px] bg-accent"
                  style={{
                    width: `${Math.max(0, Math.min(100, component.value * 100))}%`,
                  }}
                />
              </div>
            </div>
          ))}
        </dl>
        <details className="mt-4 border-t border-line pt-3">
          <summary className="flex min-h-10 cursor-pointer items-center text-xs font-medium text-ink-muted outline-none hover:text-ink focus-visible:ring-2 focus-visible:ring-accent/45">
            查看计算依据
          </summary>
          <p className="mt-2 text-[11px] leading-5 text-ink-muted">
            {suggestion.reason}
          </p>
        </details>
      </div>
    </article>
  );
}

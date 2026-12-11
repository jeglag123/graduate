import { useEffect, useRef } from "react";
import {
  CopyCheck,
  Database,
  FileStack,
  GitBranch,
  Plus,
  Sparkles,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { StatusBadge } from "../../components/ui/StatusBadge";
import {
  formatDateTime,
  formatDuration,
  formatNumber,
  formatPercent,
} from "../../lib/format";
import type { JobResponse, SearchResult } from "../../types/api";
import { AnalysisNavigation } from "../analysis/AnalysisNavigation";
import { CorePaperList } from "../papers/CorePaperList";

interface ResultsOverviewProps {
  result: SearchResult;
  job: JobResponse;
  onNewSearch: () => void;
}

export function ResultsOverview({
  result,
  job,
  onNewSearch,
}: ResultsOverviewProps) {
  const summary = result.summary;
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    headingRef.current?.focus();
  }, [result.job_id]);

  const metrics = [
    {
      label: "去重论文",
      value: formatNumber(summary.unique_count),
      detail: `原始 ${formatNumber(summary.total_count)} 篇`,
      icon: FileStack,
      tone: "text-accent",
    },
    {
      label: "数据来源",
      value: formatNumber(summary.source_count),
      detail: "含成功、空结果与失败",
      icon: Database,
      tone: "text-growth-strong",
    },
    {
      label: "引用图边",
      value: formatNumber(summary.citation_edge_count),
      detail: `${formatNumber(summary.citation_record_count)} 条引用记录`,
      icon: GitBranch,
      tone: "text-citation-strong",
    },
    {
      label: "重复率",
      value: formatPercent(summary.duplicate_rate),
      detail: `${formatNumber(summary.duplicate_count)} 篇重复`,
      icon: CopyCheck,
      tone: "text-warning-strong",
    },
  ];

  return (
    <div className="space-y-5">
      <section className="workspace-panel overflow-hidden">
        <div className="px-5 py-5 sm:px-6 sm:py-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge
                  label={job.status === "partial" ? "部分来源完成" : "检索完成"}
                  tone={job.status === "partial" ? "warning" : "growth"}
                />
                {result.is_demo ? (
                  <StatusBadge
                    label="离线演示数据"
                    tone="citation"
                    icon={
                      <Sparkles
                        size={11}
                        strokeWidth={1.9}
                        aria-hidden="true"
                      />
                    }
                  />
                ) : null}
              </div>
              <h1
                ref={headingRef}
                tabIndex={-1}
                className="mt-3 break-words text-[26px] font-semibold leading-tight tracking-[-0.03em] text-ink outline-none sm:text-[32px]"
              >
                {result.query.topic}
              </h1>
              <p className="mt-2 text-sm leading-6 text-ink-muted">
                {result.query.start_year}–{result.query.end_year} · 完成于{" "}
                {formatDateTime(job.finished_at ?? result.generated_at)} · 用时{" "}
                {formatDuration(job.duration_seconds)}
              </p>
            </div>
            <Button
              variant="secondary"
              onClick={onNewSearch}
              leadingIcon={
                <Plus size={15} strokeWidth={2} aria-hidden="true" />
              }
              className="w-full shrink-0 sm:w-auto"
            >
              新建检索
            </Button>
          </div>

          {job.status === "partial" ? (
            <div className="mt-4 rounded-[6px] border border-warning/25 bg-warning-soft px-3 py-2.5 text-xs leading-5 text-warning-strong">
              部分来源失败或超时。当前统计只基于成功返回的来源，右侧来源健康面板保留了逐源错误。
            </div>
          ) : null}

          <dl className="mt-6 grid gap-x-5 gap-y-5 border-t border-line pt-5 sm:grid-cols-2 lg:grid-cols-4">
            {metrics.map((metric) => {
              const Icon = metric.icon;
              return (
                <div key={metric.label} className="min-w-0">
                  <dt className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
                    <Icon
                      size={14}
                      strokeWidth={1.8}
                      className={metric.tone}
                      aria-hidden="true"
                    />
                    {metric.label}
                  </dt>
                  <dd className="mt-2 text-[26px] font-semibold leading-none tabular-nums tracking-[-0.025em] text-ink">
                    {metric.value}
                  </dd>
                  <dd className="mt-2 text-[11px] leading-4 text-ink-muted">
                    {metric.detail}
                  </dd>
                </div>
              );
            })}
          </dl>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.55fr)_minmax(280px,0.8fr)]">
        <CorePaperList papers={result.papers} />
        <div className="space-y-5">
          <AnalysisNavigation />
          <section className="workspace-panel px-5 py-5 sm:px-6">
            <h2 className="text-sm font-semibold text-ink">证据说明</h2>
            <ul className="mt-3 space-y-3 text-xs leading-5 text-ink-muted">
              <li>
                选题线索使用明示指标，不是统计概率或自动发现的“研究空白”。
              </li>
              <li>
                引用边只统计能够匹配到当前结果集的论文关系。
              </li>
              <li>
                来源失败不会改写为 0 结果；空结果与失败在健康面板中分开显示。
              </li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

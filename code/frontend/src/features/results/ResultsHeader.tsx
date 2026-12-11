import { useEffect, useRef } from "react";
import { Plus, Sparkles } from "lucide-react";

import { Button } from "../../components/ui/Button";
import { StatusBadge } from "../../components/ui/StatusBadge";
import {
  formatDuration,
  formatFullDateTime,
} from "../../lib/format";
import type { JobResponse, SearchResult } from "../../types/api";
import { ExportActions } from "./ExportActions";

interface ResultsHeaderProps {
  result: SearchResult;
  job: JobResponse;
  onNewSearch: () => void;
}

export function ResultsHeader({
  result,
  job,
  onNewSearch,
}: ResultsHeaderProps) {
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    headingRef.current?.focus();
  }, [result.job_id]);

  return (
    <section className="workspace-panel overflow-hidden">
      <div className="px-5 py-5 sm:px-6 sm:py-6">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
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
              {formatFullDateTime(job.finished_at ?? result.generated_at)} · 用时{" "}
              {formatDuration(job.duration_seconds)}
            </p>
          </div>
          <div className="flex shrink-0 flex-col gap-3 sm:flex-row lg:flex-col lg:items-end">
            <Button
              variant="secondary"
              onClick={onNewSearch}
              leadingIcon={
                <Plus size={15} strokeWidth={2} aria-hidden="true" />
              }
              className="w-full sm:w-auto"
            >
              新建检索
            </Button>
            <ExportActions
              jobId={job.job_id}
              formats={job.report_formats}
              isPartial={job.status === "partial"}
            />
          </div>
        </div>

        {job.status === "partial" ? (
          <div className="mt-4 rounded-[6px] border border-warning/25 bg-warning-soft px-3 py-2.5 text-xs leading-5 text-warning-strong">
            部分来源失败、超时或分析组件异常。当前统计只基于成功返回的来源；来源健康面板和导出报告保留逐源状态与分析诊断。
          </div>
        ) : null}
      </div>
    </section>
  );
}

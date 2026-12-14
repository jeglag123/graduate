import { lazy, Suspense, useId } from "react";
import { RadioTower } from "lucide-react";

import { CsvDownloadButton } from "../../components/ui/CsvDownloadButton";
import { buildSourceCsv, csvFileName } from "../../lib/csv";
import { retrySourceNotice } from "../../lib/jobState";
import { buildSourceHealthView } from "../../lib/sourceHealth";
import type {
  CapabilitiesResponse,
  DisplaySourceId,
  SourceProgress,
} from "../../types/api";
import { SourceHealthRow } from "./SourceHealthRow";
import { SourceHealthTable } from "./SourceHealthTable";


const SourceHealthBarChart = lazy(() =>
  import("../../charts/SourceHealthBarChart").then((module) => ({
    default: module.SourceHealthBarChart,
  })),
);

interface SourceHealthProps {
  selectedSources: DisplaySourceId[];
  progress: SourceProgress[];
  jobId?: string;
  topic?: string;
  isDemo?: boolean;
  embedded?: boolean;
  capabilities?: CapabilitiesResponse | null;
  retriedSources?: string[];
  sourceScope?: "current" | "merged";
}

export function SourceHealth({
  selectedSources,
  progress,
  jobId,
  topic,
  isDemo = false,
  embedded = false,
  capabilities = null,
  retriedSources = [],
  sourceScope = "current",
}: SourceHealthProps) {
  const headingId = useId();
  const retryNotice = retrySourceNotice(retriedSources);
  const rows = progress.length > 0
    ? progress
    : selectedSources.map<SourceProgress>(emptySourceProgress);
  const view = buildSourceHealthView(rows);
  const activeRows = view.rows.filter((row) => !row.retired);
  const terminalRows = activeRows.filter((row) => row.state !== null);
  const showChart =
    terminalRows.length > 0
    && terminalRows.length === activeRows.length;

  return (
    <section
      className={embedded ? "min-w-0" : "workspace-side-section"}
      aria-labelledby={headingId}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2
            id={headingId}
            className="text-sm font-semibold text-ink"
          >
            来源健康
          </h2>
          <p className="mt-1 text-xs leading-5 text-ink-muted">
            {isDemo
              ? "本地样例数据，不访问外部 API"
              : sourceScope === "merged"
                ? "合并后的结果来源"
                : progress.length > 0
                  ? "当前任务的逐源状态"
                  : "提交后逐个检测连接与返回"}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {showChart && jobId ? (
            <CsvDownloadButton
              content={buildSourceCsv(rows)}
              filename={csvFileName(
                jobId,
                topic ?? "analysis",
                "sources",
              )}
              label="来源"
            />
          ) : null}
          <RadioTower
            size={16}
            strokeWidth={1.8}
            className="mt-0.5 text-ink-faint"
            aria-hidden="true"
          />
        </div>
      </div>

      {retryNotice ? (
        <p className="mt-3 rounded-[6px] border border-citation/20 bg-citation-soft px-3 py-2 text-[11px] leading-5 text-citation-strong">
          {retryNotice}
        </p>
      ) : null}

      {view.rows.length === 0 ? (
        <p className="mt-4 rounded-[6px] border border-dashed border-line-strong px-3 py-3 text-xs leading-5 text-ink-muted">
          尚未选择数据来源。
        </p>
      ) : (
        <ul className="source-health-list mt-3 divide-y divide-line">
          {view.rows.map((row) => (
            <SourceHealthRow key={row.source} row={row} />
          ))}
        </ul>
      )}

      {showChart ? (
        <Suspense
          fallback={
            <p className="mt-4 border-t border-line pt-4 text-xs text-ink-muted">
              正在准备来源图表…
            </p>
          }
        >
          <SourceHealthBarChart rows={view.chartRows} />
        </Suspense>
      ) : null}

      <SourceHealthTable
        rows={terminalRows}
        summaryText={view.summaryText}
      />

      {capabilities && selectedSources.includes("openalex") ? (
        <div
          className="mt-3 space-y-1 border-t border-line pt-3 text-[10px] leading-4 text-ink-faint"
          aria-label="来源配置"
        >
          <p>
            {capabilities.openalex_mailto_configured
              ? "OpenAlex mailto 已配置，使用礼貌池请求。"
              : "OpenAlex mailto 未配置；建议服务端设置 OPENALEX_MAILTO。"}
          </p>
        </div>
      ) : null}
    </section>
  );
}

function emptySourceProgress(source: DisplaySourceId): SourceProgress {
  return {
    source,
    status: "queued",
    fetched_count: 0,
    quality_retained_count: 0,
    deduplicated_count: 0,
    filtered_count: 0,
    filter_reasons: {},
    elapsed_seconds: null,
    elapsed_ms: null,
    retryable: false,
    error: null,
    error_code: null,
  };
}

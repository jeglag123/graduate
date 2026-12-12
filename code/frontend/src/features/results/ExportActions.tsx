import { useState } from "react";
import {
  FileDown,
  FileText,
  LoaderCircle,
  TriangleAlert,
} from "lucide-react";

import { ApiError, api } from "../../api/client";
import { Button } from "../../components/ui/Button";

interface ExportActionsProps {
  jobId: string;
  formats: string[];
  isPartial: boolean;
}

type ReportFormat = "md" | "csv";

export function ExportActions({
  jobId,
  formats,
  isPartial,
}: ExportActionsProps) {
  const [pending, setPending] = useState<ReportFormat | null>(null);
  const [failedFormat, setFailedFormat] =
    useState<ReportFormat | null>(null);
  const [notice, setNotice] = useState<{
    tone: "success" | "danger";
    message: string;
  } | null>(null);

  async function handleDownload(format: ReportFormat) {
    setPending(format);
    setNotice(null);
    setFailedFormat(null);
    try {
      const report = await api.downloadReport(jobId, format);
      const url = URL.createObjectURL(report.blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = report.filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      setNotice({
        tone: "success",
        message: `${format === "md" ? "Markdown" : "CSV"} 报告已开始下载。`,
      });
    } catch (caught) {
      const message =
        caught instanceof ApiError
          ? caught.status === 409
            ? `报告尚未生成：${caught.message}`
            : caught.message
          : "报告下载失败，请稍后重试。";
      setNotice({ tone: "danger", message });
      setFailedFormat(format);
    } finally {
      setPending(null);
    }
  }

  return (
    <div className="min-w-0">
      <div className="flex flex-wrap items-center gap-2">
        <ExportButton
          format="md"
          label="Markdown"
          pending={pending === "md"}
          disabled={!formats.includes("md") || pending !== null}
          onDownload={handleDownload}
        />
        <ExportButton
          format="csv"
          label="CSV"
          pending={pending === "csv"}
          disabled={!formats.includes("csv") || pending !== null}
          onDownload={handleDownload}
        />
      </div>
      <p className="mt-2 max-w-[46ch] text-[11px] leading-5 text-ink-faint">
        {isPartial
          ? "部分来源完成时仍可导出；报告会保留失败来源与未完成分析说明。"
          : "报告包含查询、来源状态、论文附录和当前分析口径。"}
      </p>
      {notice ? (
        <p
          className={[
            "mt-2 flex max-w-[52ch] items-start gap-1.5 text-xs leading-5",
            notice.tone === "danger"
              ? "text-danger-strong"
              : "text-growth-strong",
          ].join(" ")}
          role={notice.tone === "danger" ? "alert" : "status"}
          aria-live="polite"
        >
          {notice.tone === "danger" ? (
            <TriangleAlert
              size={13}
              strokeWidth={1.9}
              className="mt-0.5 shrink-0"
              aria-hidden="true"
            />
          ) : (
            <FileText
              size={13}
              strokeWidth={1.9}
              className="mt-0.5 shrink-0"
              aria-hidden="true"
            />
          )}
          {notice.message}
        </p>
      ) : null}
      {failedFormat ? (
        <button
          type="button"
          onClick={() => void handleDownload(failedFormat)}
          className="mt-2 inline-flex min-h-10 items-center rounded-[5px] border border-line bg-surface px-3 text-xs font-medium text-ink hover:border-line-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/45"
        >
          重试下载
        </button>
      ) : null}
    </div>
  );
}

function ExportButton({
  format,
  label,
  pending,
  disabled,
  onDownload,
}: {
  format: ReportFormat;
  label: string;
  pending: boolean;
  disabled: boolean;
  onDownload: (format: ReportFormat) => Promise<void>;
}) {
  return (
    <Button
      variant="secondary"
      size="sm"
      className="min-w-[104px] flex-1"
      disabled={disabled}
      onClick={() => void onDownload(format)}
      leadingIcon={
        pending ? (
          <LoaderCircle
            size={14}
            strokeWidth={2}
            className="animate-spin"
            aria-hidden="true"
          />
        ) : (
          <FileDown size={14} strokeWidth={1.9} aria-hidden="true" />
        )
      }
      title={disabled ? `${label} 报告当前不可用` : `下载 ${label} 报告`}
    >
      {pending ? "准备下载" : label}
    </Button>
  );
}

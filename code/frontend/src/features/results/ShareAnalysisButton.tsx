import { useState } from "react";
import { Check, Copy, TriangleAlert } from "lucide-react";

import { Button } from "../../components/ui/Button";
import { workspaceUrl } from "../../lib/urlState";
import type { AnalysisViewId } from "../../types/api";

interface ShareAnalysisButtonProps {
  jobId: string;
  activeView: AnalysisViewId;
}

export function ShareAnalysisButton({
  jobId,
  activeView,
}: ShareAnalysisButtonProps) {
  const [notice, setNotice] = useState<{
    tone: "success" | "danger";
    message: string;
  } | null>(null);

  async function handleCopy() {
    try {
      const url = workspaceUrl(window.location.href, jobId, activeView);
      await copyText(url);
      setNotice({
        tone: "success",
        message: "分析链接已复制，可在当前浏览器或新窗口打开。",
      });
    } catch {
      setNotice({
        tone: "danger",
        message: "无法复制链接，请检查浏览器剪贴板权限后重试。",
      });
    }
  }

  return (
    <div className="min-w-0">
      <Button
        variant="secondary"
        onClick={() => void handleCopy()}
        aria-label="复制分析链接"
        title="复制分析链接"
        leadingIcon={
          notice?.tone === "success" ? (
            <Check size={15} strokeWidth={2} aria-hidden="true" />
          ) : (
            <Copy size={15} strokeWidth={1.9} aria-hidden="true" />
          )
        }
        className="w-full sm:w-auto"
      >
        {notice?.tone === "success" ? "链接已复制" : "分享链接"}
      </Button>
      {notice ? (
        <p
          className={[
            "mt-2 flex max-w-[48ch] items-start gap-1.5 text-xs leading-5",
            notice.tone === "danger"
              ? "text-danger-strong"
              : "text-growth-strong",
          ].join(" ")}
          role={notice.tone === "danger" ? "alert" : "status"}
        >
          {notice.tone === "danger" ? (
            <TriangleAlert
              size={13}
              strokeWidth={1.9}
              className="mt-0.5 shrink-0"
              aria-hidden="true"
            />
          ) : null}
          {notice.message}
        </p>
      ) : null}
    </div>
  );
}

async function copyText(value: string): Promise<void> {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const field = document.createElement("textarea");
  field.value = value;
  field.setAttribute("readonly", "");
  field.style.position = "fixed";
  field.style.opacity = "0";
  document.body.appendChild(field);
  field.select();
  const copied = document.execCommand("copy");
  field.remove();
  if (!copied) {
    throw new Error("copy command was rejected");
  }
}

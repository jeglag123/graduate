import { useState } from "react";
import {
  Check,
  Copy,
  TriangleAlert,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { copyTextWithFallback } from "../../lib/clipboard";
import { formatGBTCitation } from "../../lib/gbtCitation";
import type { Paper } from "../../types/api";

type CopyNotice = {
  tone: "success" | "danger";
  message: string;
};

export function CopyCitationButton({ paper }: { paper: Paper }) {
  const [notice, setNotice] = useState<CopyNotice | null>(null);

  async function handleCopy() {
    try {
      await copyTextWithFallback(formatGBTCitation(paper));
      setNotice({
        tone: "success",
        message: "GB/T 7714 引用已复制到剪贴板。",
      });
    } catch {
      setNotice({
        tone: "danger",
        message: "复制失败，请检查浏览器剪贴板权限后重试。",
      });
    }
  }

  return (
    <section
      className="rounded-[7px] border border-line bg-surface-strong px-3 py-3"
      aria-labelledby="paper-citation-copy-heading"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3
            id="paper-citation-copy-heading"
            className="text-sm font-semibold text-ink"
          >
            引用
          </h3>
          <p className="mt-1 text-[11px] leading-5 text-ink-muted">
            GB/T 7714-2015 顺序编码制
          </p>
        </div>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => void handleCopy()}
          leadingIcon={
            notice?.tone === "success" ? (
              <Check size={14} strokeWidth={2} aria-hidden="true" />
            ) : (
              <Copy size={14} strokeWidth={1.9} aria-hidden="true" />
            )
          }
          title="复制 GB/T 7714 引用"
        >
          {notice?.tone === "success" ? "引用已复制" : "复制引用"}
        </Button>
      </div>
      <p
        className="mt-2 text-[10px] leading-4 text-ink-faint"
        role="status"
        aria-live="polite"
        aria-atomic="true"
      >
        单篇复制以 [1] 作为当前顺序编码序号，不影响正文编号。
        {notice ? ` ${notice.message}` : ""}
      </p>
      {notice?.tone === "danger" ? (
        <p
          className="mt-1 flex items-start gap-1.5 text-xs leading-5 text-danger-strong"
          role="alert"
        >
          <TriangleAlert
            size={13}
            strokeWidth={1.9}
            className="mt-0.5 shrink-0"
            aria-hidden="true"
          />
          {notice.message}
        </p>
      ) : null}
    </section>
  );
}

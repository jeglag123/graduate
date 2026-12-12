import { BadgeCheck, CircleAlert } from "lucide-react";

import {
  paperMetadataComplete,
  paperMetadataMissingFields,
} from "../../lib/paperMetadata";
import type { Paper } from "../../types/api";

export function PaperMetadataBadge({ paper }: { paper: Paper }) {
  const missing = paperMetadataMissingFields(paper);
  const complete = paperMetadataComplete(paper);
  const Icon = complete ? BadgeCheck : CircleAlert;

  return (
    <span
      className={[
        "inline-flex min-h-6 items-center gap-1 rounded-[5px] border px-1.5 py-0.5 text-[10px] font-medium",
        complete
          ? "border-growth/20 bg-growth-soft text-growth-strong"
          : "border-warning/20 bg-warning-soft text-warning-strong",
      ].join(" ")}
      title={
        complete
          ? "作者、摘要、DOI、期刊和年份均已收录"
          : `缺少 ${missing.length} 项核查字段`
      }
    >
      <Icon size={11} strokeWidth={1.9} aria-hidden="true" />
      {complete ? "元数据完整" : `元数据部分缺失 ${missing.length}`}
    </span>
  );
}

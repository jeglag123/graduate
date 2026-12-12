import {
  BadgeCheck,
  CircleAlert,
  TriangleAlert,
} from "lucide-react";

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
    <span className="inline-flex flex-wrap items-center gap-1.5">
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
      <PaperQualityFlags paper={paper} />
    </span>
  );
}

const QUALITY_FLAG_LABELS: Record<string, string> = {
  low_quality_included: "低质量记录",
  cover_page: "封面页",
  table_of_contents: "目录",
  editorial_board: "编委会",
  front_matter: "前页",
  index_page: "索引页",
  isbn_page: "ISBN 页",
  publisher_note: "出版说明",
  ieee_computer_society_front_matter: "IEEE 前页",
  placeholder_title: "占位题名",
};

export function PaperQualityFlags({ paper }: { paper: Paper }) {
  const flags = (paper.quality_flags ?? []).filter(
    (flag) => !["metadata_incomplete", "authors_missing"].includes(flag),
  );
  if (flags.length === 0) {
    return null;
  }
  return (
    <>
      {flags.map((flag) => (
        <span
          key={flag}
          className="inline-flex min-h-6 items-center gap-1 rounded-[5px] border border-danger/20 bg-danger-soft px-1.5 py-0.5 text-[10px] font-medium text-danger-strong"
          title={`quality_flags: ${flag}`}
        >
          <TriangleAlert
            size={11}
            strokeWidth={1.9}
            aria-hidden="true"
          />
          {QUALITY_FLAG_LABELS[flag] ?? flag}
        </span>
      ))}
    </>
  );
}

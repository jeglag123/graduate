import { Check, Minus } from "lucide-react";

import {
  PAPER_METADATA_FIELDS,
  paperMetadataMissingFields,
} from "../../lib/paperMetadata";
import type { Paper } from "../../types/api";

export function PaperMetadataCompleteness({ paper }: { paper: Paper }) {
  const missing = new Set(paperMetadataMissingFields(paper));
  const available = PAPER_METADATA_FIELDS.length - missing.size;

  return (
    <section aria-labelledby="paper-metadata-completeness-heading">
      <div className="flex items-baseline justify-between gap-3">
        <h3
          id="paper-metadata-completeness-heading"
          className="text-sm font-semibold text-ink"
        >
          元数据完整度
        </h3>
        <span className="text-[11px] font-medium tabular-nums text-ink-muted">
          {available} / {PAPER_METADATA_FIELDS.length}
        </span>
      </div>
      <ul className="mt-3 grid gap-2 sm:grid-cols-2">
        {PAPER_METADATA_FIELDS.map(({ key, label }) => {
          const present = !missing.has(key);
          const Icon = present ? Check : Minus;
          return (
            <li
              key={key}
              className="flex min-h-8 items-center justify-between gap-3 rounded-[5px] border border-line bg-surface-strong px-2.5 py-1.5 text-[11px]"
            >
              <span className="text-ink-muted">{label}</span>
              <span
                className={[
                  "inline-flex items-center gap-1 font-medium",
                  present ? "text-growth-strong" : "text-warning-strong",
                ].join(" ")}
              >
                <Icon size={11} strokeWidth={2} aria-hidden="true" />
                {present ? "已收录" : "缺失"}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

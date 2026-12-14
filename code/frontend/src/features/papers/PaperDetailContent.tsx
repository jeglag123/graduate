import { ExternalLink, FileText, Quote } from "lucide-react";
import type { ReactNode } from "react";

import { formatNumber } from "../../lib/format";
import {
  doiUrl,
  formatAuthors,
  sourceSummary,
} from "../../lib/paperMetadata";
import type { Paper } from "../../types/api";
import { CopyCitationButton } from "./CopyCitationButton";
import { PaperMetadataCompleteness } from "./PaperMetadataCompleteness";
import { PaperQualityFlags } from "./PaperMetadataBadge";

export function PaperDetailContent({ paper }: { paper: Paper }) {
  return (
    <div className="space-y-6 px-5 py-5 sm:px-6">
      <PaperMetadataCompleteness paper={paper} />
      <PaperQualityFlags paper={paper} />
      <CopyCitationButton paper={paper} />

      <dl className="grid gap-x-5 gap-y-4 border-t border-line pt-5 text-xs sm:grid-cols-2">
        <Detail
          label="作者"
          value={formatAuthors(paper.authors, 8) ?? "作者字段未收录"}
        />
        <Detail
          label="期刊 / 会议"
          value={paper.venue ?? "未记录"}
        />
        <Detail
          label="年份"
          value={paper.year === null ? "年份缺失" : String(paper.year)}
        />
        <Detail label="来源" value={sourceSummary(paper.source)} />
        <Detail
          label="被引次数"
          value={`${formatNumber(paper.citation_count)} 次`}
          icon={<Quote size={13} strokeWidth={1.8} />}
        />
        <Detail
          label="DOI"
          value={paper.doi ?? "未记录"}
          action={
            paper.doi ? (
              <a
                href={doiUrl(paper.doi)}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-10 items-center gap-1 text-citation-strong underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-citation/45"
                aria-label={`在新窗口打开 DOI：${paper.doi}`}
              >
                打开 DOI
                <ExternalLink
                  size={12}
                  strokeWidth={1.9}
                  aria-hidden="true"
                />
              </a>
            ) : undefined
          }
        />
      </dl>

      <section aria-labelledby="paper-abstract-heading">
        <h3
          id="paper-abstract-heading"
          className="flex items-center gap-1.5 text-sm font-semibold text-ink"
        >
          <FileText size={15} strokeWidth={1.8} aria-hidden="true" />
          摘要
        </h3>
        <p className="mt-3 break-words text-sm leading-7 text-ink-muted">
          {paper.abstract || "当前来源未提供摘要。"}
        </p>
      </section>

      {paper.keywords.length > 0 ? (
        <section aria-labelledby="paper-keywords-heading">
          <h3
            id="paper-keywords-heading"
            className="text-sm font-semibold text-ink"
          >
            关键词
          </h3>
          <ul className="mt-3 flex flex-wrap gap-1.5">
            {paper.keywords.map((keyword) => (
              <li
                key={keyword}
                className="rounded-[5px] border border-line bg-surface-strong px-2 py-1 text-[11px] text-ink-muted"
              >
                {keyword}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

function Detail({
  label,
  value,
  icon,
  action,
}: {
  label: string;
  value: string;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="min-w-0">
      <dt className="text-ink-faint">{label}</dt>
      <dd className="mt-1 break-words leading-6 text-ink">
        <span className="inline-flex min-w-0 max-w-full items-start gap-1.5 break-all">
          {icon}
          {value}
        </span>
        {action ? <span className="mt-1 block">{action}</span> : null}
      </dd>
    </div>
  );
}

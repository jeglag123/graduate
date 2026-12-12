import { Lightbulb, Unlink2 } from "lucide-react";

import { rankedCitationDiagnostics } from "../../lib/diagnostics";
import { formatNumber } from "../../lib/format";

export function CitationDiagnostics({
  reasons,
}: {
  reasons: Record<string, number>;
}) {
  const diagnostics = rankedCitationDiagnostics(reasons);
  if (diagnostics.length === 0) {
    return null;
  }

  return (
    <section
      className="workspace-panel overflow-hidden"
      aria-labelledby="unmatched-citation-heading"
    >
      <div className="flex items-start gap-2.5 border-b border-line px-5 py-4 sm:px-6">
        <Unlink2
          size={17}
          strokeWidth={1.8}
          className="mt-0.5 shrink-0 text-warning-strong"
          aria-hidden="true"
        />
        <div>
          <h2
            id="unmatched-citation-heading"
            className="text-[17px] font-semibold tracking-[-0.015em] text-ink"
          >
            未匹配原因与恢复建议
          </h2>
          <p className="mt-1 text-sm leading-6 text-ink-muted">
            这些记录保留在诊断中，不会被伪造为引用边。
          </p>
        </div>
      </div>
      <dl className="divide-y divide-line">
        {diagnostics.map((diagnostic) => (
          <div
            key={diagnostic.code}
            className="grid gap-3 px-5 py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:px-6"
          >
            <div className="min-w-0">
              <dt className="break-words text-sm font-semibold text-ink">
                {diagnostic.title}
              </dt>
              <dd className="mt-1 text-xs leading-5 text-ink-muted">
                {diagnostic.explanation}
              </dd>
              <dd className="mt-2 flex items-start gap-1.5 text-xs leading-5 text-citation-strong">
                <Lightbulb
                  size={13}
                  strokeWidth={1.8}
                  className="mt-1 shrink-0"
                  aria-hidden="true"
                />
                {diagnostic.suggestion}
              </dd>
              <dd className="mt-1 break-all font-mono text-[10px] text-ink-faint">
                {diagnostic.code}
              </dd>
            </div>
            <dd className="text-left tabular-nums text-ink sm:text-right">
              <span className="text-lg font-semibold">
                {formatNumber(diagnostic.count)}
              </span>
              <span className="ml-1 text-[10px] text-ink-faint">条</span>
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

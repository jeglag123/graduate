import type { SourceHealthRow } from "../../lib/sourceHealth";


export function SourceHealthTable({
  rows,
  summaryText,
}: {
  rows: SourceHealthRow[];
  summaryText: string;
}) {
  if (rows.length === 0) {
    return null;
  }
  return (
    <div
      className="mt-3 border-t border-line pt-3"
      data-source-health-summary
    >
      <p className="break-words text-[10px] font-medium leading-4 text-ink">
        {summaryText}
      </p>
      <ul className="mt-2 space-y-1.5 text-[10px] leading-4 text-ink-muted">
        {rows.map((row) => (
          <li
            key={row.source}
            className="break-words"
            data-source-summary={row.source}
          >
            {row.summaryText}
          </li>
        ))}
      </ul>
    </div>
  );
}

import {
  Ban,
  CheckCircle2,
  CircleDashed,
  CircleX,
  Clock3,
  LoaderCircle,
  MinusCircle,
} from "lucide-react";

import { StatusBadge } from "../../components/ui/StatusBadge";
import type { SourceHealthRow as SourceHealthRowModel } from "../../lib/sourceHealth";


export function SourceHealthRow({
  row,
}: {
  row: SourceHealthRowModel;
}) {
  return (
    <li
      className="source-health-row gap-3 py-3"
      data-source-health-state={row.state ?? row.status}
      title={row.tooltipText}
    >
      <div className="flex min-w-0 items-start gap-2.5">
        <SourceStatusIcon row={row} />
        <div className="min-w-0">
          <p className="break-words text-xs font-semibold text-ink">
            {row.label}
          </p>
          <p className="mt-0.5 break-words text-[11px] leading-4 text-ink-muted">
            {row.metricText}
          </p>
          {row.detailText ? (
            <p className="mt-1 break-words text-[10px] leading-4 text-ink-faint">
              {row.detailText}
            </p>
          ) : null}
        </div>
      </div>
      <StatusBadge
        label={row.statusLabel}
        tone={row.statusTone}
        className="source-health-status self-start"
      />
    </li>
  );
}

function SourceStatusIcon({ row }: { row: SourceHealthRowModel }) {
  const common = {
    size: 16,
    strokeWidth: 1.9,
    "aria-hidden": true,
  } as const;
  if (row.retired) {
    return <Ban {...common} className="mt-0.5 shrink-0 text-ink-faint" />;
  }
  if (row.status === "running") {
    return (
      <LoaderCircle
        {...common}
        className="mt-0.5 shrink-0 animate-spin text-accent"
      />
    );
  }
  if (row.state === "success") {
    return (
      <CheckCircle2
        {...common}
        className="mt-0.5 shrink-0 text-growth-strong"
      />
    );
  }
  if (row.state === "empty") {
    return (
      <MinusCircle
        {...common}
        className="mt-0.5 shrink-0 text-warning-strong"
      />
    );
  }
  if (row.state === "failed") {
    return (
      <CircleX
        {...common}
        className="mt-0.5 shrink-0 text-danger"
      />
    );
  }
  if (row.status === "queued") {
    return (
      <CircleDashed
        {...common}
        className="mt-0.5 shrink-0 text-ink-faint"
      />
    );
  }
  return (
    <Clock3
      {...common}
      className="mt-0.5 shrink-0 text-ink-faint"
    />
  );
}

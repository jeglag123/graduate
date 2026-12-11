import type { ReactNode } from "react";

import type { StatusTone } from "../../lib/format";

interface StatusBadgeProps {
  label: string;
  tone?: StatusTone;
  icon?: ReactNode;
  className?: string;
}

const TONES: Record<StatusTone, string> = {
  neutral: "border-line bg-surface-strong text-ink-muted",
  accent: "border-accent/20 bg-accent-soft text-accent-strong",
  growth: "border-growth/20 bg-growth-soft text-growth-strong",
  warning: "border-warning/25 bg-warning-soft text-warning-strong",
  danger: "border-danger/25 bg-danger-soft text-danger-strong",
  citation: "border-citation/20 bg-citation-soft text-citation-strong",
};

export function StatusBadge({
  label,
  tone = "neutral",
  icon,
  className = "",
}: StatusBadgeProps) {
  return (
    <span
      className={[
        "inline-flex min-h-6 items-center gap-1.5 rounded-[6px] border px-2 py-0.5 text-[11px] font-semibold leading-4",
        TONES[tone],
        className,
      ].join(" ")}
    >
      {icon ?? (
        <span
          className="h-1.5 w-1.5 rounded-full bg-current"
          aria-hidden="true"
        />
      )}
      {label}
    </span>
  );
}

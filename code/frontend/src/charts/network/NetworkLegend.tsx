import { ArrowRight, RotateCcw } from "lucide-react";

import type { NetworkLegendItem, NetworkVariant } from "./networkTypes";

interface NetworkLegendProps {
  items: NetworkLegendItem[];
  variant: NetworkVariant;
  visibleEdgeCount: number;
  totalEdgeCount: number;
  hasSelfLoop: boolean;
}

export function NetworkLegend({
  items,
  variant,
  visibleEdgeCount,
  totalEdgeCount,
  hasSelfLoop,
}: NetworkLegendProps) {
  return (
    <div className="flex flex-col gap-2 border-t border-line px-3 py-3 text-[10px] leading-4 text-ink-muted sm:flex-row sm:items-center sm:justify-between">
      <ul className="flex flex-wrap gap-x-3 gap-y-1.5" aria-label="网络图例">
        {items.map((item) => (
          <li key={item.label} className="inline-flex items-center gap-1.5">
            <span
              className={
                item.shape === "line"
                  ? "h-0.5 w-4 rounded-full"
                  : "h-2 w-2 rounded-full"
              }
              style={{ backgroundColor: item.color }}
              aria-hidden="true"
            />
            {item.label}
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-ink-faint">
        {variant === "citation" ? (
          <span className="inline-flex items-center gap-1">
            <ArrowRight size={12} strokeWidth={1.8} aria-hidden="true" />
            引用论文指向被引论文
          </span>
        ) : (
          <span>连线越粗表示共现支持越高</span>
        )}
        {hasSelfLoop ? (
          <span className="inline-flex items-center gap-1">
            <RotateCcw size={11} strokeWidth={1.8} aria-hidden="true" />
            自环
          </span>
        ) : null}
        <span className="tabular-nums">
          高权重边 {visibleEdgeCount} / {totalEdgeCount}
        </span>
      </div>
    </div>
  );
}

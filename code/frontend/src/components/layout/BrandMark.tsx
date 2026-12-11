import { Waypoints } from "lucide-react";

interface BrandMarkProps {
  compact?: boolean;
}

export function BrandMark({ compact = false }: BrandMarkProps) {
  return (
    <span
      className={[
        "grid shrink-0 place-items-center rounded-[8px] bg-accent text-white shadow-[0_1px_2px_rgba(15,118,110,0.18)]",
        compact ? "h-9 w-9" : "h-8 w-8",
      ].join(" ")}
      aria-hidden="true"
    >
      <Waypoints size={compact ? 19 : 17} strokeWidth={1.9} />
    </span>
  );
}

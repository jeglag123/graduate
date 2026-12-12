import type { RefObject } from "react";
import { Check } from "lucide-react";

import { SOURCE_DEFINITIONS } from "../../lib/sources";
import type { SourceId } from "../../types/api";

interface SourceSelectorProps {
  selectedSources: SourceId[];
  onToggle: (source: SourceId) => void;
  error?: string;
  errorId: string;
  fieldsetRef: RefObject<HTMLFieldSetElement | null>;
}

export function SourceSelector({
  selectedSources,
  onToggle,
  error,
  errorId,
  fieldsetRef,
}: SourceSelectorProps) {
  return (
    <fieldset
      ref={fieldsetRef}
      tabIndex={-1}
      aria-describedby={error ? errorId : undefined}
      className="min-w-0"
    >
      <legend className="mb-2 flex w-full items-center justify-between gap-3 text-sm font-medium text-ink">
        <span>
          数据来源 <span className="text-danger">*</span>
        </span>
        <span className="text-[11px] font-normal text-ink-faint">
          已选 {selectedSources.length}/{SOURCE_DEFINITIONS.length}
        </span>
      </legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {SOURCE_DEFINITIONS.map((source) => {
          const selected = selectedSources.includes(source.id);
          return (
            <label
              key={source.id}
              className={[
                "group flex min-h-[58px] cursor-pointer items-center gap-3 rounded-[7px] border px-3 py-2.5 transition-[border-color,background-color,box-shadow] duration-200 focus-within:ring-2 focus-within:ring-accent/25",
                selected
                  ? "border-accent/30 bg-accent-soft"
                  : "border-line bg-surface hover:border-line-strong hover:bg-surface-strong",
              ].join(" ")}
            >
              <input
                type="checkbox"
                name="sources"
                value={source.id}
                checked={selected}
                onChange={() => onToggle(source.id)}
                className="sr-only"
              />
              <span
                className={[
                  "grid h-5 w-5 shrink-0 place-items-center rounded-[5px] border transition-colors duration-200",
                  selected
                    ? "border-accent bg-accent text-white"
                    : "border-line-strong bg-surface text-transparent",
                ].join(" ")}
                aria-hidden="true"
              >
                <Check size={13} strokeWidth={2.4} />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-medium text-ink">
                  {source.label}
                </span>
                <span className="mt-0.5 block truncate text-[11px] text-ink-muted">
                  {source.description}
                </span>
              </span>
            </label>
          );
        })}
      </div>
      {error ? (
        <p id={errorId} className="mt-2 text-xs font-medium text-danger">
          {error}
        </p>
      ) : null}
    </fieldset>
  );
}

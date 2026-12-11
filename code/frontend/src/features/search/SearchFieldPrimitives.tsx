import type { ReactNode, RefObject } from "react";
import { CalendarDays } from "lucide-react";

import { MAX_YEAR, MIN_YEAR } from "./searchValidation";

export const INPUT_CLASS =
  "h-11 w-full rounded-[7px] border border-line bg-surface px-3 text-sm text-ink shadow-[0_1px_1px_rgba(23,34,29,0.03)] outline-none transition-[border-color,box-shadow,background-color] duration-200 placeholder:text-ink-faint hover:border-line-strong focus:border-accent focus:ring-2 focus:ring-accent/20 disabled:cursor-not-allowed disabled:bg-surface-strong disabled:text-ink-muted";

export function YearField({
  id,
  name,
  label,
  value,
  error,
  inputRef,
  onChange,
}: {
  id: string;
  name: string;
  label: string;
  value: string;
  error?: string;
  inputRef: RefObject<HTMLInputElement | null>;
  onChange: (value: string) => void;
}) {
  return (
    <div>
      <label
        htmlFor={id}
        className="mb-2 flex items-center gap-1.5 text-sm font-medium text-ink"
      >
        <CalendarDays size={15} strokeWidth={1.8} aria-hidden="true" />
        {label}
      </label>
      <input
        ref={inputRef}
        id={id}
        name={name}
        type="number"
        inputMode="numeric"
        min={MIN_YEAR}
        max={MAX_YEAR}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={INPUT_CLASS}
      />
      {error ? (
        <p id={`${id}-error`} className="mt-2 text-xs font-medium text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function FieldMessage({
  id,
  error,
  children,
}: {
  id: string;
  error?: string;
  children: ReactNode;
}) {
  return (
    <p
      id={id}
      className={[
        "mt-2 text-xs leading-5",
        error ? "font-medium text-danger" : "text-ink-muted",
      ].join(" ")}
    >
      {error ?? children}
    </p>
  );
}

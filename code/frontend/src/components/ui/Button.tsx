import {
  forwardRef,
  type ButtonHTMLAttributes,
  type ReactNode,
} from "react";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  leadingIcon?: ReactNode;
  trailingIcon?: ReactNode;
}

const VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "border border-accent bg-accent text-white shadow-[0_1px_2px_rgba(15,118,110,0.18)] hover:border-accent-strong hover:bg-accent-strong active:translate-y-px disabled:border-line disabled:bg-line-strong disabled:text-ink-muted",
  secondary:
    "border border-line bg-surface text-ink shadow-[0_1px_2px_rgba(23,34,29,0.04)] hover:border-line-strong hover:bg-surface-strong active:translate-y-px disabled:text-ink-faint",
  ghost:
    "border border-transparent bg-transparent text-ink-muted hover:bg-surface-strong hover:text-ink active:translate-y-px disabled:text-ink-faint",
  danger:
    "border border-danger/25 bg-danger-soft text-danger hover:border-danger/45 hover:bg-danger-soft-strong active:translate-y-px disabled:text-ink-faint",
};

const SIZES: Record<ButtonSize, string> = {
  sm: "min-h-10 px-3 text-xs",
  md: "min-h-11 px-4 text-sm",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      className = "",
      variant = "secondary",
      size = "md",
      leadingIcon,
      trailingIcon,
      children,
      type = "button",
      ...props
    },
    ref,
  ) {
    return (
      <button
        ref={ref}
        type={type}
        className={[
          "inline-flex items-center justify-center gap-2 rounded-[7px] font-medium transition-[background-color,border-color,color,transform,box-shadow] duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55 focus-visible:ring-offset-2 focus-visible:ring-offset-canvas disabled:cursor-not-allowed disabled:transform-none",
          VARIANTS[variant],
          SIZES[size],
          className,
        ].join(" ")}
        {...props}
      >
        {leadingIcon}
        <span>{children}</span>
        {trailingIcon}
      </button>
    );
  },
);

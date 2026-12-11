import { AlertTriangle, RotateCw, X } from "lucide-react";

import { Button } from "../ui/Button";
import type { WorkspaceErrorState } from "../../types/api";

interface WorkspaceErrorPanelProps {
  error: WorkspaceErrorState;
  onRetry?: () => void;
  onDismiss?: () => void;
}

export function WorkspaceErrorPanel({
  error,
  onRetry,
  onDismiss,
}: WorkspaceErrorPanelProps) {
  return (
    <section
      className="rounded-[8px] border border-danger/25 bg-danger-soft px-4 py-4 sm:px-5"
      role="alert"
      aria-live="assertive"
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-[6px] bg-surface/70 text-danger">
          <AlertTriangle size={17} strokeWidth={1.8} aria-hidden="true" />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-sm font-semibold text-danger-strong">
            {error.title}
          </h2>
          <p className="mt-1 max-w-[70ch] text-sm leading-6 text-ink">
            {error.message}
          </p>
          {error.recoverySteps?.length ? (
            <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-xs leading-5 text-ink-muted">
              {error.recoverySteps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          ) : null}
          {error.fieldErrors ? (
            <p className="mt-2 text-xs leading-5 text-danger-strong">
              已定位到表单字段，请按字段提示修改后重新提交。
            </p>
          ) : null}
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {onRetry ? (
              <Button
                variant="secondary"
                size="sm"
                onClick={onRetry}
                leadingIcon={
                  <RotateCw size={14} strokeWidth={1.9} aria-hidden="true" />
                }
              >
                重试
              </Button>
            ) : null}
            {onDismiss ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={onDismiss}
                leadingIcon={
                  <X size={14} strokeWidth={1.9} aria-hidden="true" />
                }
              >
                关闭提示
              </Button>
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}

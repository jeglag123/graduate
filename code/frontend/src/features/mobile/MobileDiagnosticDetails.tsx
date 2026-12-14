import {
  CheckCircle2,
  CircleAlert,
  Clock3,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import type { MobileDiagnosticsState } from "../../hooks/useMobileDiagnostics";
import {
  MINIMUM_TOUCH_TARGET_PX,
  sourceCapabilityRows,
  type ClockDifference,
  type TouchTargetAssessment,
  type ViewportDiagnostics,
} from "../../lib/mobileDiagnostics";

export function HealthDetails({
  diagnostics,
}: {
  diagnostics: MobileDiagnosticsState;
}) {
  if (diagnostics.healthStatus === "checking") {
    return <LoadingLine label="正在读取健康接口…" />;
  }
  if (diagnostics.healthStatus === "error" || !diagnostics.health) {
    return (
      <ErrorNotice
        title="健康接口不可用"
        message={
          diagnostics.healthError ??
          "无法读取正式服务身份，请确认后端仍在运行。"
        }
        onRetry={diagnostics.refresh}
      />
    );
  }
  const health = diagnostics.health.health;
  return (
    <dl className="mobile-diagnostic-list">
      <DiagnosticRow label="Service" value={health.service} />
      <DiagnosticRow label="Runtime" value={health.runtime} />
      <DiagnosticRow label="Version" value={health.version} />
    </dl>
  );
}

export function CapabilityDetails({
  diagnostics,
  clockDifference,
}: {
  diagnostics: MobileDiagnosticsState;
  clockDifference: ClockDifference | null;
}) {
  if (diagnostics.capabilitiesStatus === "checking") {
    return <LoadingLine label="正在读取三源能力…" />;
  }
  if (
    diagnostics.capabilitiesStatus === "error" ||
    !diagnostics.capabilities
  ) {
    return (
      <ErrorNotice
        title="三源能力暂不可用"
        message={
          diagnostics.capabilitiesError ??
          "能力接口没有返回可读取状态。"
        }
        onRetry={diagnostics.refresh}
      />
    );
  }
  const rows = sourceCapabilityRows(diagnostics.capabilities);
  return (
    <div className="space-y-4">
      <ul className="grid grid-cols-3 gap-2" aria-label="三源能力布尔状态">
        {rows.map((row) => (
          <li
            key={row.source}
            className="min-w-0 rounded-[6px] border border-line bg-surface-strong px-2.5 py-3"
            data-source-capability={row.source}
            data-available={row.available ? "true" : "false"}
          >
            <div className="flex min-w-0 items-center gap-1.5">
              {row.available ? (
                <CheckCircle2
                  className="shrink-0 text-growth"
                  size={14}
                  aria-hidden="true"
                />
              ) : (
                <CircleAlert
                  className="shrink-0 text-danger"
                  size={14}
                  aria-hidden="true"
                />
              )}
              <span className="truncate text-xs font-semibold">
                {row.label}
              </span>
            </div>
            <p
              className={[
                "mt-2 text-[11px] font-medium",
                row.available ? "text-growth-strong" : "text-danger-strong",
              ].join(" ")}
            >
              {row.available ? "true · 可用" : "false · 不可用"}
            </p>
          </li>
        ))}
      </ul>
      <div className="rounded-[6px] border border-line bg-canvas/60 p-3">
        <div className="flex items-start gap-2">
          <Clock3
            className="mt-0.5 shrink-0 text-citation-strong"
            size={15}
            aria-hidden="true"
          />
          <div className="min-w-0">
            <p className="text-xs font-semibold text-ink">
              {clockDifference?.label ?? "无法计算时间差"}
            </p>
            <p className="mt-1 text-[11px] leading-5 text-ink-faint">
              {clockDifference?.sourceLabel ??
                "响应未提供可解析的 HTTP Date header，未推测服务端时间。"}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export function ViewportDetails({
  viewport,
}: {
  viewport: ViewportDiagnostics | null;
}) {
  if (!viewport) {
    return <LoadingLine label="正在读取视口…" />;
  }
  return (
    <dl className="mobile-diagnostic-list" data-diagnostic="viewport">
      <DiagnosticRow
        label="Viewport"
        value={`${viewport.width} × ${viewport.height}px`}
      />
      <DiagnosticRow
        label="触屏"
        value={viewport.hasTouch ? "是（检测到触点）" : "否"}
      />
      <DiagnosticRow
        label="Device pixel ratio"
        value={formatDpr(viewport.devicePixelRatio)}
      />
    </dl>
  );
}

export function TouchTargetDetails({
  assessment,
  onMeasure,
}: {
  assessment: TouchTargetAssessment | null;
  onMeasure: () => void;
}) {
  if (!assessment) {
    return <LoadingLine label="正在测量关键触控目标…" />;
  }
  const passed = assessment.passed;
  return (
    <div
      className="space-y-3"
      data-touch-target-result={passed ? "pass" : "fail"}
    >
      <div className="flex items-center gap-2">
        {passed ? (
          <CheckCircle2
            className="text-growth"
            size={17}
            aria-hidden="true"
          />
        ) : (
          <CircleAlert
            className="text-danger"
            size={17}
            aria-hidden="true"
          />
        )}
        <p className="text-sm font-semibold">
          {passed ? "通过" : "未通过"}
        </p>
      </div>
      <p className="text-xs leading-5 text-ink-muted">
        已实测 {assessment.count} 个关键目标，最小{" "}
        {assessment.minimumWidth === null
          ? "不可用"
          : `${assessment.minimumWidth.toFixed(1)} × ${assessment.minimumHeight?.toFixed(1)}px`}
        ；要求宽高均 ≥ {MINIMUM_TOUCH_TARGET_PX}px。
      </p>
      {assessment.failures.length > 0 ? (
        <ul className="space-y-1 text-[11px] leading-5 text-danger-strong">
          {assessment.failures.slice(0, 4).map((item) => (
            <li key={`${item.label}-${item.width}-${item.height}`}>
              {item.label}：{item.width.toFixed(1)} ×{" "}
              {item.height.toFixed(1)}px
            </li>
          ))}
        </ul>
      ) : null}
      <Button
        variant="ghost"
        size="sm"
        onClick={onMeasure}
        leadingIcon={<RefreshCw size={13} aria-hidden="true" />}
        data-mobile-touch-target
      >
        重新测量
      </Button>
    </div>
  );
}

function DiagnosticRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_minmax(8.5rem,auto)] items-start gap-3 py-2.5">
      <dt className="text-xs text-ink-muted">{label}</dt>
      <dd className="min-w-0 break-words text-right font-mono text-xs font-semibold text-ink">
        {value}
      </dd>
    </div>
  );
}

function LoadingLine({ label }: { label: string }) {
  return (
    <div
      className="flex min-h-12 items-center gap-2 text-xs text-ink-muted"
      role="status"
      aria-live="polite"
    >
      <LoaderCircle
        className="animate-spin text-accent"
        size={15}
        aria-hidden="true"
      />
      {label}
    </div>
  );
}

function ErrorNotice({
  title,
  message,
  onRetry,
}: {
  title: string;
  message: string;
  onRetry: () => void;
}) {
  return (
    <div role="alert" aria-live="assertive">
      <p className="text-sm font-semibold text-danger-strong">{title}</p>
      <p className="mt-2 break-words text-xs leading-5 text-ink-muted">
        {message}
      </p>
      <Button
        variant="secondary"
        size="sm"
        className="mt-3"
        onClick={onRetry}
        leadingIcon={<RefreshCw size={13} aria-hidden="true" />}
        data-mobile-touch-target
      >
        重新检查
      </Button>
    </div>
  );
}

function formatDpr(value: number): string {
  if (!Number.isFinite(value) || value <= 0) {
    return "不可用";
  }
  return Number.isInteger(value) ? value.toFixed(0) : value.toFixed(2);
}

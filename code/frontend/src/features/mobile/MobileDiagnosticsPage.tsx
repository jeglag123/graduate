import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  CircleAlert,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  Smartphone,
} from "lucide-react";

import { BrandMark } from "../../components/layout/BrandMark";
import { Button } from "../../components/ui/Button";
import { StatusBadge } from "../../components/ui/StatusBadge";
import {
  useMobileDiagnostics,
  type MobileDiagnosticsState,
} from "../../hooks/useMobileDiagnostics";
import {
  calculateClockDifference,
  collectTouchTargetMeasurements,
  readViewportDiagnostics,
  summarizeTouchTargets,
  type TouchTargetAssessment,
  type ViewportDiagnostics,
} from "../../lib/mobileDiagnostics";
import {
  CapabilitiesDiagnosticSection,
  ServiceDiagnosticSection,
  TouchTargetsDiagnosticSection,
  ViewportDiagnosticSection,
} from "./MobileDiagnosticSections";

export function MobileDiagnosticsPage() {
  const diagnostics = useMobileDiagnostics();
  const [viewport, setViewport] =
    useState<ViewportDiagnostics | null>(() => readViewportDiagnostics());
  const [touchTargets, setTouchTargets] =
    useState<TouchTargetAssessment | null>(null);

  const measure = useCallback(() => {
    setViewport(readViewportDiagnostics());
    setTouchTargets(
      summarizeTouchTargets(collectTouchTargetMeasurements()),
    );
  }, []);

  useEffect(() => {
    document.title = "移动端自检 · 文脉";
    const frame = window.requestAnimationFrame(measure);
    window.addEventListener("resize", measure);
    window.addEventListener("orientationchange", measure);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("resize", measure);
      window.removeEventListener("orientationchange", measure);
    };
  }, [measure]);

  useEffect(() => {
    window.requestAnimationFrame(measure);
  }, [
    diagnostics.capabilitiesStatus,
    diagnostics.healthStatus,
    measure,
  ]);

  return (
    <MobileDiagnosticsView
      diagnostics={diagnostics}
      viewport={viewport}
      touchTargets={touchTargets}
      onMeasure={measure}
    />
  );
}

interface MobileDiagnosticsViewProps {
  diagnostics: MobileDiagnosticsState;
  viewport: ViewportDiagnostics | null;
  touchTargets: TouchTargetAssessment | null;
  onMeasure: () => void;
}

export function MobileDiagnosticsView({
  diagnostics,
  viewport,
  touchTargets,
  onMeasure,
}: MobileDiagnosticsViewProps) {
  const clockDifference = diagnostics.health
    ? calculateClockDifference(
        diagnostics.health.serverDate,
        diagnostics.health.requestedAt,
        diagnostics.health.receivedAt,
      )
    : null;

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <a href="#mobile-main" className="skip-link">
        跳到主要内容
      </a>
      <header className="sticky top-0 z-30 border-b border-line bg-canvas">
        <div className="mx-auto flex min-h-16 w-full max-w-[1180px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <a
            href="/"
            className="flex min-h-10 min-w-10 items-center gap-2 rounded-[7px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55"
            aria-label="返回文脉工作台"
            title="返回工作台"
            data-mobile-touch-target
          >
            <BrandMark />
            <span className="text-sm font-semibold">文脉</span>
            <span className="hidden text-xs font-normal text-ink-muted sm:inline">
              Research Atlas
            </span>
          </a>
          <div className="flex items-center gap-2">
            <StatusBadge
              label={
                diagnostics.healthStatus === "ready"
                  ? "服务已连接"
                  : diagnostics.healthStatus === "checking"
                    ? "正在检查"
                    : "服务不可用"
              }
              tone={
                diagnostics.healthStatus === "ready"
                  ? "growth"
                  : diagnostics.healthStatus === "checking"
                    ? "neutral"
                    : "danger"
              }
              icon={
                diagnostics.healthStatus === "checking" ? (
                  <LoaderCircle
                    className="animate-spin"
                    size={11}
                    aria-hidden="true"
                  />
                ) : diagnostics.healthStatus === "ready" ? (
                  <ShieldCheck size={11} aria-hidden="true" />
                ) : (
                  <CircleAlert size={11} aria-hidden="true" />
                )
              }
            />
            <a
              href="/"
              className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded-[7px] border border-line bg-surface px-3 text-xs font-medium text-ink-muted hover:border-line-strong hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/55"
              data-mobile-touch-target
            >
              <ArrowLeft size={14} aria-hidden="true" />
              <span className="hidden min-[360px]:inline">工作台</span>
            </a>
          </div>
        </div>
      </header>

      <main
        id="mobile-main"
        tabIndex={-1}
        className="mobile-diagnostics-main mx-auto w-full max-w-[1180px] px-4 pb-8 pt-7 outline-none sm:px-6 lg:px-8 lg:pt-10"
      >
        <div className="max-w-[72ch]">
          <div className="flex items-center gap-2 text-accent-strong">
            <Smartphone size={17} strokeWidth={1.9} aria-hidden="true" />
            <p className="text-xs font-semibold">设备连接诊断</p>
          </div>
          <h1 className="mt-2 text-[30px] font-semibold leading-[1.12] tracking-[-0.03em] sm:text-[38px]">
            移动端自检
          </h1>
          <p className="mt-3 text-sm leading-6 text-ink-muted">
            核对当前设备、正式服务身份和三源可用状态。
          </p>
        </div>

        <div className="workspace-panel mt-6 overflow-hidden">
          <div className="grid md:grid-cols-2">
            <ServiceDiagnosticSection diagnostics={diagnostics} />
            <CapabilitiesDiagnosticSection
              diagnostics={diagnostics}
              clockDifference={clockDifference}
              className="border-t md:border-l md:border-t-0"
            />
            <ViewportDiagnosticSection
              viewport={viewport}
              className="border-t md:border-t"
            />
            <TouchTargetsDiagnosticSection
              assessment={touchTargets}
              onMeasure={onMeasure}
              className="border-t md:border-l"
            />
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              diagnostics.refresh();
              onMeasure();
            }}
            leadingIcon={<RefreshCw size={14} aria-hidden="true" />}
            data-mobile-touch-target
          >
            重新检测
          </Button>
        </div>
      </main>
    </div>
  );
}

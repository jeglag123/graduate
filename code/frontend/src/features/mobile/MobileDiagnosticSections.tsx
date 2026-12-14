import type { ReactNode } from "react";
import {
  CheckCircle2,
  Gauge,
  MonitorSmartphone,
  ShieldCheck,
} from "lucide-react";

import type { MobileDiagnosticsState } from "../../hooks/useMobileDiagnostics";
import type {
  ClockDifference,
  TouchTargetAssessment,
  ViewportDiagnostics,
} from "../../lib/mobileDiagnostics";
import {
  CapabilityDetails,
  HealthDetails,
  TouchTargetDetails,
  ViewportDetails,
} from "./MobileDiagnosticDetails";

export function ServiceDiagnosticSection({
  diagnostics,
}: {
  diagnostics: MobileDiagnosticsState;
}) {
  return (
    <DiagnosticSection
      id="mobile-service-heading"
      title="服务身份"
      icon={<ShieldCheck size={16} aria-hidden="true" />}
    >
      <HealthDetails diagnostics={diagnostics} />
    </DiagnosticSection>
  );
}

export function CapabilitiesDiagnosticSection({
  diagnostics,
  clockDifference,
  className,
}: {
  diagnostics: MobileDiagnosticsState;
  clockDifference: ClockDifference | null;
  className?: string;
}) {
  return (
    <DiagnosticSection
      id="mobile-sources-heading"
      title="三源能力"
      icon={<Gauge size={16} aria-hidden="true" />}
      className={className}
    >
      <CapabilityDetails
        diagnostics={diagnostics}
        clockDifference={clockDifference}
      />
    </DiagnosticSection>
  );
}

export function ViewportDiagnosticSection({
  viewport,
  className,
}: {
  viewport: ViewportDiagnostics | null;
  className?: string;
}) {
  return (
    <DiagnosticSection
      id="mobile-viewport-heading"
      title="设备环境"
      icon={<MonitorSmartphone size={16} aria-hidden="true" />}
      className={className}
    >
      <ViewportDetails viewport={viewport} />
    </DiagnosticSection>
  );
}

export function TouchTargetsDiagnosticSection({
  assessment,
  onMeasure,
  className,
}: {
  assessment: TouchTargetAssessment | null;
  onMeasure: () => void;
  className?: string;
}) {
  return (
    <DiagnosticSection
      id="mobile-touch-heading"
      title="触控目标"
      icon={<CheckCircle2 size={16} aria-hidden="true" />}
      className={className}
    >
      <TouchTargetDetails
        assessment={assessment}
        onMeasure={onMeasure}
      />
    </DiagnosticSection>
  );
}

function DiagnosticSection({
  id,
  title,
  icon,
  className = "",
  children,
}: {
  id: string;
  title: string;
  icon: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section
      aria-labelledby={id}
      className={["min-w-0 border-line p-5 sm:p-6", className].join(" ")}
    >
      <div className="flex items-center gap-2">
        <span className="grid h-8 w-8 place-items-center rounded-[6px] border border-line bg-surface-strong text-accent-strong">
          {icon}
        </span>
        <h2 id={id} className="text-sm font-semibold text-ink">
          {title}
        </h2>
      </div>
      <div className="mt-4 min-w-0">{children}</div>
    </section>
  );
}

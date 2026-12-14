import { SOURCE_IDS, type SourceId } from "../types/api";

export const MOBILE_DIAGNOSTICS_PATH = "/mobile";
export const MINIMUM_TOUCH_TARGET_PX = 40;

export const SOURCE_LABELS: Record<SourceId, string> = {
  crossref: "Crossref",
  openalex: "OpenAlex",
  arxiv: "arXiv",
};

export interface ClockDifference {
  offsetMilliseconds: number;
  label: string;
  sourceLabel: string;
}

export interface ViewportDiagnostics {
  width: number;
  height: number;
  hasTouch: boolean;
  devicePixelRatio: number;
}

export interface TouchTargetMeasurement {
  label: string;
  width: number;
  height: number;
}

export interface TouchTargetAssessment {
  passed: boolean;
  count: number;
  minimumWidth: number | null;
  minimumHeight: number | null;
  failures: TouchTargetMeasurement[];
}

export function isMobileDiagnosticsPath(pathname: string): boolean {
  const normalized = pathname.replace(/\/+$/, "") || "/";
  return normalized.toLowerCase() === MOBILE_DIAGNOSTICS_PATH;
}

export function calculateClockDifference(
  serverDate: string | null,
  requestedAt: number,
  receivedAt: number,
): ClockDifference | null {
  if (!serverDate || !Number.isFinite(requestedAt) || !Number.isFinite(receivedAt)) {
    return null;
  }
  const serverTime = Date.parse(serverDate);
  if (!Number.isFinite(serverTime)) {
    return null;
  }
  const midpoint = requestedAt + Math.max(0, receivedAt - requestedAt) / 2;
  const offsetMilliseconds = serverTime - midpoint;
  const absoluteSeconds = Math.abs(offsetMilliseconds) / 1000;
  const roundedSeconds = absoluteSeconds.toFixed(1);
  let label = `已同步（差 ${roundedSeconds} 秒）`;
  if (offsetMilliseconds > 50) {
    label = `客户端比服务端慢约 ${roundedSeconds} 秒`;
  } else if (offsetMilliseconds < -50) {
    label = `客户端比服务端快约 ${roundedSeconds} 秒`;
  }
  return {
    offsetMilliseconds,
    label,
    sourceLabel: "HTTP Date header（秒级）",
  };
}

export function readViewportDiagnostics(): ViewportDiagnostics | null {
  if (typeof window === "undefined" || typeof navigator === "undefined") {
    return null;
  }
  return {
    width: window.innerWidth,
    height: window.innerHeight,
    hasTouch: navigator.maxTouchPoints > 0,
    devicePixelRatio: window.devicePixelRatio,
  };
}

export function summarizeTouchTargets(
  measurements: TouchTargetMeasurement[],
): TouchTargetAssessment {
  const measured = measurements.filter(
    (item) =>
      Number.isFinite(item.width) &&
      Number.isFinite(item.height) &&
      item.width > 1 &&
      item.height > 1,
  );
  const failures = measured.filter(
    (item) =>
      item.width < MINIMUM_TOUCH_TARGET_PX ||
      item.height < MINIMUM_TOUCH_TARGET_PX,
  );
  return {
    passed: measured.length > 0 && failures.length === 0,
    count: measured.length,
    minimumWidth: measured.length
      ? Math.min(...measured.map((item) => item.width))
      : null,
    minimumHeight: measured.length
      ? Math.min(...measured.map((item) => item.height))
      : null,
    failures,
  };
}

export function collectTouchTargetMeasurements(
  root: ParentNode = document,
): TouchTargetMeasurement[] {
  return Array.from(
    root.querySelectorAll<HTMLElement>("[data-mobile-touch-target]"),
  )
    .filter((element) => {
      const style = window.getComputedStyle(element);
      const box = element.getBoundingClientRect();
      return (
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        Number(style.opacity) !== 0 &&
        box.width > 1 &&
        box.height > 1
      );
    })
    .map((element) => {
      const box = element.getBoundingClientRect();
      return {
        label:
          element.getAttribute("aria-label") ??
          element.textContent?.trim() ??
          element.tagName.toLowerCase(),
        width: box.width,
        height: box.height,
      };
    });
}

export function sourceCapabilityRows(
  capabilities: { source_capabilities?: Partial<Record<SourceId, boolean>> } | null,
): Array<{ source: SourceId; label: string; available: boolean }> {
  return SOURCE_IDS.map((source) => ({
    source,
    label: SOURCE_LABELS[source],
    available: capabilities?.source_capabilities?.[source] === true,
  }));
}

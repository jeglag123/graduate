import {
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  ArrowDown,
  Check,
  LoaderCircle,
  TriangleAlert,
} from "lucide-react";

import {
  canStartPullRefresh,
  pullRefreshDistance,
  pullRefreshReachedThreshold,
} from "../../lib/pullToRefresh";

type PullPhase =
  | "idle"
  | "pulling"
  | "ready"
  | "refreshing"
  | "success"
  | "error";

interface PullToRefreshProps {
  onRefresh: () => Promise<void>;
  children: ReactNode;
}

export function PullToRefresh({
  onRefresh,
  children,
}: PullToRefreshProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onRefreshRef = useRef(onRefresh);
  const refreshingRef = useRef(false);
  const distanceRef = useRef(0);
  const resetTimerRef = useRef<number | null>(null);
  const [isTouchDevice, setIsTouchDevice] = useState(false);
  const [distance, setDistance] = useState(0);
  const [phase, setPhase] = useState<PullPhase>("idle");

  onRefreshRef.current = onRefresh;

  useEffect(() => {
    const coarsePointer =
      window.matchMedia?.("(pointer: coarse)").matches ?? false;
    setIsTouchDevice(
      coarsePointer || navigator.maxTouchPoints > 0,
    );
  }, []);

  useEffect(() => {
    const node = containerRef.current;
    if (!node || !isTouchDevice) {
      return;
    }

    let startY: number | null = null;
    let startX: number | null = null;
    let active = false;
    let disposed = false;

    function clearResetTimer() {
      if (resetTimerRef.current !== null) {
        window.clearTimeout(resetTimerRef.current);
        resetTimerRef.current = null;
      }
    }

    function resetPull() {
      startY = null;
      startX = null;
      active = false;
      distanceRef.current = 0;
      setDistance(0);
      setPhase("idle");
    }

    async function refresh() {
      if (refreshingRef.current) {
        return;
      }
      clearResetTimer();
      refreshingRef.current = true;
      setPhase("refreshing");
      distanceRef.current = 48;
      setDistance(48);
      try {
        await onRefreshRef.current();
        if (disposed) {
          return;
        }
        setPhase("success");
      } catch {
        if (disposed) {
          return;
        }
        setPhase("error");
      } finally {
        refreshingRef.current = false;
        if (!disposed) {
          resetTimerRef.current = window.setTimeout(
            resetPull,
            1_800,
          );
        }
      }
    }

    function handleTouchStart(event: TouchEvent) {
      if (event.touches.length !== 1) {
        return;
      }
      const target =
        event.target instanceof Element ? event.target : null;
      if (target?.closest('[role="dialog"]')) {
        return;
      }
      if (
        !canStartPullRefresh({
          isTouchDevice: true,
          atTop: window.scrollY <= 1,
          refreshing: refreshingRef.current,
        })
      ) {
        return;
      }
      const touch = event.touches[0];
      startY = touch.clientY;
      startX = touch.clientX;
      active = true;
      clearResetTimer();
      setPhase("pulling");
      setDistance(0);
    }

    function handleTouchMove(event: TouchEvent) {
      if (!active || startY === null || startX === null) {
        return;
      }
      const touch = event.touches[0];
      const deltaY = touch.clientY - startY;
      const deltaX = touch.clientX - startX;
      if (Math.abs(deltaX) > Math.abs(deltaY) * 1.2) {
        resetPull();
        return;
      }
      if (deltaY <= 0 || window.scrollY > 1) {
        resetPull();
        return;
      }
      event.preventDefault();
      const nextDistance = pullRefreshDistance(deltaY);
      distanceRef.current = nextDistance;
      setDistance(nextDistance);
      setPhase(
        pullRefreshReachedThreshold(nextDistance)
          ? "ready"
          : "pulling",
      );
    }

    function handleTouchEnd() {
      if (!active) {
        return;
      }
      active = false;
      startY = null;
      startX = null;
      if (pullRefreshReachedThreshold(distanceRef.current)) {
        void refresh();
      } else {
        resetPull();
      }
    }

    node.addEventListener("touchstart", handleTouchStart, {
      passive: true,
    });
    node.addEventListener("touchmove", handleTouchMove, {
      passive: false,
    });
    node.addEventListener("touchend", handleTouchEnd);
    node.addEventListener("touchcancel", resetPull);
    return () => {
      disposed = true;
      clearResetTimer();
      node.removeEventListener("touchstart", handleTouchStart);
      node.removeEventListener("touchmove", handleTouchMove);
      node.removeEventListener("touchend", handleTouchEnd);
      node.removeEventListener("touchcancel", resetPull);
    };
  }, [isTouchDevice]);

  const indicatorHeight =
    phase === "refreshing" ||
    phase === "success" ||
    phase === "error"
      ? 48
      : distance;
  const statusText = pullStatusText(phase);

  return (
    <div
      ref={containerRef}
      className="min-w-0"
      data-pull-refresh-state={phase}
      style={{ overscrollBehaviorY: "contain" }}
    >
      <div
        className="overflow-hidden transition-[height] duration-150 ease-out"
        style={{ height: indicatorHeight }}
        aria-hidden={phase === "idle"}
      >
        <div
          className="flex h-12 items-center justify-center gap-2 border-b border-line bg-accent-soft px-4 text-xs font-medium text-accent-strong"
          role="status"
          aria-live="polite"
          aria-atomic="true"
          data-pull-refresh-indicator
        >
          <PullStatusIcon phase={phase} />
          <span>{statusText}</span>
        </div>
      </div>
      {children}
    </div>
  );
}

function PullStatusIcon({ phase }: { phase: PullPhase }) {
  if (phase === "refreshing") {
    return (
      <LoaderCircle
        size={15}
        strokeWidth={2}
        className="animate-spin"
        aria-hidden="true"
      />
    );
  }
  if (phase === "success") {
    return (
      <Check
        size={15}
        strokeWidth={2}
        aria-hidden="true"
      />
    );
  }
  if (phase === "error") {
    return (
      <TriangleAlert
        size={15}
        strokeWidth={1.9}
        className="text-danger"
        aria-hidden="true"
      />
    );
  }
  return (
    <ArrowDown
      size={15}
      strokeWidth={1.9}
      className={[
        "transition-transform duration-150",
        phase === "ready" ? "rotate-180" : "",
      ].join(" ")}
      aria-hidden="true"
    />
  );
}

function pullStatusText(phase: PullPhase): string {
  if (phase === "ready") {
    return "松开刷新结果";
  }
  if (phase === "refreshing") {
    return "正在刷新结果…";
  }
  if (phase === "success") {
    return "结果已刷新";
  }
  if (phase === "error") {
    return "刷新失败，已保留当前结果";
  }
  return "下拉刷新结果";
}

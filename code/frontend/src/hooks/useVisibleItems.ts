import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  autoLoadMode,
  nextVisibleCount,
} from "../lib/pagination";

interface UseVisibleItemsOptions {
  autoLoadOnMobile?: boolean;
  rootMargin?: string;
}

export function useVisibleItems(
  total: number,
  pageSize: number,
  resetKey: string,
  options: UseVisibleItemsOptions = {},
) {
  const safeTotal = Math.max(0, Math.trunc(total));
  const safePageSize = Math.max(1, Math.trunc(pageSize));
  const [visibleCount, setVisibleCount] = useState(() =>
    Math.min(safeTotal, safePageSize),
  );
  const [mobileObserver, setMobileObserver] = useState({
    isMobile: false,
    observerAvailable: false,
  });
  const sentinelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setVisibleCount(Math.min(safeTotal, safePageSize));
  }, [resetKey, safePageSize, safeTotal]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    const media = window.matchMedia?.("(max-width: 767px)");
    const update = () =>
      setMobileObserver({
        isMobile: media
          ? media.matches
          : window.innerWidth <= 767,
        observerAvailable:
          typeof window.IntersectionObserver !== "undefined",
      });
    update();
    if (media?.addEventListener) {
      media.addEventListener("change", update);
      return () => media.removeEventListener("change", update);
    }
    media?.addListener?.(update);
    window.addEventListener("resize", update);
    return () => {
      media?.removeListener?.(update);
      window.removeEventListener("resize", update);
    };
  }, []);

  const loadMore = useCallback(() => {
    setVisibleCount((current) =>
      nextVisibleCount(current, safeTotal, safePageSize),
    );
  }, [safePageSize, safeTotal]);

  const mode = options.autoLoadOnMobile
    ? autoLoadMode({
        isMobile: mobileObserver.isMobile,
        intersectionObserverAvailable:
          mobileObserver.observerAvailable,
      })
    : "manual";
  const hasMore =
    Math.min(visibleCount, safeTotal) < safeTotal;

  useEffect(() => {
    if (mode !== "observer" || !hasMore) {
      return;
    }
    const sentinel = sentinelRef.current;
    if (!sentinel) {
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          loadMore();
        }
      },
      {
        rootMargin:
          options.rootMargin ?? "0px 0px 160px 0px",
      },
    );
    observer.observe(sentinel);
    return () => observer.disconnect();
  }, [hasMore, loadMore, mode, options.rootMargin, visibleCount]);

  return {
    visibleCount: Math.min(visibleCount, safeTotal),
    hasMore,
    loadMore,
    showMore: loadMore,
    showAll: () => setVisibleCount(safeTotal),
    sentinelRef,
    autoLoad: mode,
  };
}

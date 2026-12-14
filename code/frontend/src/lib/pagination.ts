export function nextVisibleCount(
  current: number,
  total: number,
  pageSize: number,
): number {
  const safeTotal = Math.max(0, Math.trunc(total));
  const safeCurrent = Math.min(
    safeTotal,
    Math.max(0, Math.trunc(current)),
  );
  const safePageSize = Math.max(1, Math.trunc(pageSize));
  return Math.min(safeTotal, safeCurrent + safePageSize);
}

export function pageSlice<T>(items: readonly T[], visible: number): T[] {
  return items.slice(0, Math.max(0, Math.trunc(visible)));
}

export function autoLoadMode({
  isMobile,
  intersectionObserverAvailable,
}: {
  isMobile: boolean;
  intersectionObserverAvailable: boolean;
}): "observer" | "manual" {
  return isMobile && intersectionObserverAvailable
    ? "observer"
    : "manual";
}

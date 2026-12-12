import { useEffect, useState } from "react";

import { nextVisibleCount } from "../lib/pagination";

export function useVisibleItems(
  total: number,
  pageSize: number,
  resetKey: string,
) {
  const safeTotal = Math.max(0, Math.trunc(total));
  const safePageSize = Math.max(1, Math.trunc(pageSize));
  const [visibleCount, setVisibleCount] = useState(() =>
    Math.min(safeTotal, safePageSize),
  );

  useEffect(() => {
    setVisibleCount(Math.min(safeTotal, safePageSize));
  }, [resetKey, safePageSize, safeTotal]);

  return {
    visibleCount: Math.min(visibleCount, safeTotal),
    hasMore: visibleCount < safeTotal,
    showMore: () =>
      setVisibleCount((current) =>
        nextVisibleCount(current, safeTotal, safePageSize),
      ),
    showAll: () => setVisibleCount(safeTotal),
  };
}

export const PULL_REFRESH_THRESHOLD = 64;
export const PULL_REFRESH_MAX_DISTANCE = 96;

export function pullRefreshDistance(deltaY: number): number {
  if (!Number.isFinite(deltaY) || deltaY <= 0) {
    return 0;
  }
  return Math.min(
    PULL_REFRESH_MAX_DISTANCE,
    Math.round(deltaY * 0.45),
  );
}

export function pullRefreshReachedThreshold(distance: number): boolean {
  return distance >= PULL_REFRESH_THRESHOLD;
}

export function canStartPullRefresh({
  isTouchDevice,
  atTop,
  refreshing,
}: {
  isTouchDevice: boolean;
  atTop: boolean;
  refreshing: boolean;
}): boolean {
  return isTouchDevice && atTop && !refreshing;
}

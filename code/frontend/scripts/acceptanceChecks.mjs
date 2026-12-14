export const MINIMUM_TOUCH_TARGET_PX = 40;


export function meetsMinimumTarget(
  width,
  height,
  minimum = MINIMUM_TOUCH_TARGET_PX,
) {
  return (
    Number.isFinite(width) &&
    Number.isFinite(height) &&
    width >= minimum &&
    height >= minimum
  );
}


export function isClippedContent({
  clientWidth,
  scrollWidth,
  clientHeight,
  scrollHeight,
  overflowX,
  overflowY,
  tolerance = 2,
}) {
  const clipsHorizontally =
    ["hidden", "clip"].includes(overflowX) &&
    scrollWidth > clientWidth + tolerance;
  const clipsVertically =
    ["hidden", "clip"].includes(overflowY) &&
    scrollHeight > clientHeight + tolerance;
  return clipsHorizontally || clipsVertically;
}


export function rectanglesOverlap(left, right, tolerance = 2) {
  const width =
    Math.min(left.right, right.right) -
    Math.max(left.left, right.left);
  const height =
    Math.min(left.bottom, right.bottom) -
    Math.max(left.top, right.top);
  return width > tolerance && height > tolerance;
}


export function isStrictDomOrder(indices) {
  return indices.every(
    (value, index) =>
      Number.isInteger(value) &&
      value >= 0 &&
      (index === 0 || value > indices[index - 1]),
  );
}


export function displayRounded(value, decimals = 0) {
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}

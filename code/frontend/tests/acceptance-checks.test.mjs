import assert from "node:assert/strict";
import test from "node:test";

import {
  isClippedContent,
  isStrictDomOrder,
  meetsMinimumTarget,
  rectanglesOverlap,
} from "../scripts/acceptanceChecks.mjs";


test("touch target checks use raw dimensions without rounding", () => {
  assert.equal(meetsMinimumTarget(39.6, 40), false);
  assert.equal(meetsMinimumTarget(40, 39.6), false);
  assert.equal(meetsMinimumTarget(40, 40), true);
});


test("clipping checks catch horizontal and vertical hidden overflow", () => {
  assert.equal(
    isClippedContent({
      clientWidth: 80,
      scrollWidth: 96,
      clientHeight: 20,
      scrollHeight: 20,
      overflowX: "hidden",
      overflowY: "visible",
    }),
    true,
  );
  assert.equal(
    isClippedContent({
      clientWidth: 80,
      scrollWidth: 80,
      clientHeight: 20,
      scrollHeight: 32,
      overflowX: "visible",
      overflowY: "clip",
    }),
    true,
  );
  assert.equal(
    isClippedContent({
      clientWidth: 80,
      scrollWidth: 82,
      clientHeight: 20,
      scrollHeight: 22,
      overflowX: "visible",
      overflowY: "visible",
    }),
    false,
  );
});


test("overlap checks catch known intersecting rectangles", () => {
  assert.equal(
    rectanglesOverlap(
      { left: 0, right: 50, top: 0, bottom: 20 },
      { left: 40, right: 80, top: 10, bottom: 30 },
    ),
    true,
  );
  assert.equal(
    rectanglesOverlap(
      { left: 0, right: 50, top: 0, bottom: 20 },
      { left: 49, right: 80, top: 18, bottom: 30 },
    ),
    false,
  );
});


test("tab order rejects hidden or visual-order regressions", () => {
  assert.equal(isStrictDomOrder([2, 4, 9, 13]), true);
  assert.equal(isStrictDomOrder([2, 9, 4, 13]), false);
  assert.equal(isStrictDomOrder([2, 2, 4]), false);
});

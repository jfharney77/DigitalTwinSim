// The order's round trip through the URL hash.
import { test } from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_ORDER, isOrderHash, orderFromHash, orderHash } from "../src/order.ts";

test("the default order has no hash", () => {
  assert.equal(orderHash(DEFAULT_ORDER), "");
  assert.deepEqual(orderFromHash(""), DEFAULT_ORDER);
});

test("only the parts that differ are written, and they read back", () => {
  const refused = { ...DEFAULT_ORDER, card: "rtx-5060" as const };
  assert.equal(orderHash(refused), "#card=rtx-5060");
  assert.deepEqual(orderFromHash("#card=rtx-5060"), refused);
  const large = { cpu: "ultra7-265" as const, card: "rtx-5060" as const, supply: "360" as const };
  assert.equal(orderHash(large), "#cpu=ultra7-265&card=rtx-5060&supply=360");
  assert.deepEqual(orderFromHash(orderHash(large)), large);
});

test("an unknown part keeps its default and other pages' hashes are not orders", () => {
  assert.deepEqual(orderFromHash("#card=rtx-5090&supply=360"), { ...DEFAULT_ORDER, supply: "360" });
  assert.deepEqual(orderFromHash("#supply=260"), DEFAULT_ORDER);
  for (const h of ["#tour", "#anatomy/psu", "#step=3", "#phase=full"]) {
    assert.equal(isOrderHash(h), false);
    assert.deepEqual(orderFromHash(h), DEFAULT_ORDER);
  }
  assert.equal(isOrderHash("#supply=360"), true);
});

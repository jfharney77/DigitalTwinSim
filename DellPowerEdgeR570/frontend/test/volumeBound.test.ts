import assert from "node:assert/strict";
import { test } from "node:test";

import { fewestText, serversCellText, volumeBoundText } from "../src/volumeBound.ts";

test("the bound reads as servers and the resource that sets it", () => {
  assert.equal(volumeBoundText({ volumeBound: 4, volumeBoundBy: "power" }), "4 servers, by watts");
  assert.equal(volumeBoundText({ volumeBound: 4, volumeBoundBy: "memory" }), "4 servers, by memory");
  assert.equal(volumeBoundText({ volumeBound: 3, volumeBoundBy: "cores" }), "3 servers, by cores");
  assert.equal(
    volumeBoundText({ volumeBound: 2, volumeBoundBy: "accelerators" }),
    "2 servers, by accelerator positions",
  );
});

test("one server is singular", () => {
  assert.equal(volumeBoundText({ volumeBound: 1, volumeBoundBy: "cores" }), "1 server, by cores");
});

test("an empty fleet has nothing to place", () => {
  assert.equal(volumeBoundText({ volumeBound: 0, volumeBoundBy: null }), "nothing to place");
});

test("a bound with no named resource still reads", () => {
  assert.equal(volumeBoundText({ volumeBound: 2, volumeBoundBy: null }), "2 servers");
});

const big = {
  packedServers: 6, boundServers: 6, boundKind: "big-item" as const,
  boundResource: "power" as const, serversAboveBound: 0, provedFewest: true,
};
const volume = {
  packedServers: 4, boundServers: 4, boundKind: "volume" as const,
  boundResource: "memory" as const, serversAboveBound: 0, provedFewest: true,
};
const gap = {
  packedServers: 4, boundServers: 3, boundKind: "volume" as const,
  boundResource: "cores" as const, serversAboveBound: 1, provedFewest: false,
};

test("a proved count names the bound that proves it", () => {
  assert.equal(fewestText(big), "6, proved by the watts per workload");
  assert.equal(fewestText(volume), "4, proved by total memory");
});

test("a count above the bound is never called the fewest", () => {
  assert.equal(fewestText(gap), "at least 3; 4 used, not proved fewest");
  assert.equal(serversCellText(4, gap), "4 (bound 3, not proved fewest)");
});

test("the servers cell marks a proved count and keeps a spare out of it", () => {
  assert.equal(serversCellText(6, big), "6, the fewest");
  assert.equal(serversCellText(7, big), "7: 6 is the fewest, plus a spare");
});

test("before the bounds load the cell is the bare count", () => {
  assert.equal(serversCellText(5, undefined), "5");
  assert.equal(fewestText(null), "nothing to place");
});

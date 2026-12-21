// DCI-387: the faceplate helpers behind PortView. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  airRole,
  cageLook,
  cages,
  describePorts,
  loadOpacity,
  loadRatio,
  moduleOut,
  opticsBadge,
  portList,
} from "../src/ports.ts";
import type { PortOptic } from "../src/types.ts";

const optic = (over: Partial<PortOptic>): PortOptic => ({
  port: 1, watts: 15, ceilingWatts: 15, verdict: "fits", reason: "",
  checked: true, powered: true, linkUp: true, ...over,
});

test("32 cages in two rows of sixteen fit inside the block without overlap", () => {
  const cs = cages(6.5, 38.5, 80, 18);
  assert.equal(cs.length, 32);
  assert.deepEqual(cs.map((c) => c.port).sort((a, b) => a - b), Array.from({ length: 32 }, (_, i) => i + 1));
  for (const c of cs) {
    assert.ok(c.x >= 6.5 && c.x + c.w <= 86.5, `x ${c.x}`);
    // The label line above and the sum line below stay free.
    assert.ok(c.y >= 38.5 + 4 && c.y + c.h <= 38.5 + 18 - 3.4, `y ${c.y}`);
  }
  for (let i = 0; i < cs.length; i++)
    for (let j = i + 1; j < cs.length; j++) {
      const a = cs[i], b = cs[j];
      const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
      assert.ok(apart, `${i} overlaps ${j}`);
    }
  // Odd ports on the top row, even on the bottom, left to right.
  assert.equal(cs[0].port, 1);
  assert.equal(cs[16].port, 2);
  assert.ok(cs[16].y > cs[0].y && cs[16].x === cs[0].x);
});

test("a cage's look follows the check, then the power", () => {
  assert.equal(cageLook(optic({ checked: false, powered: false })), "unjudged");
  assert.equal(cageLook(optic({})), "fits");
  assert.equal(cageLook(optic({ watts: 20, ceilingWatts: 20, verdict: "fits-high-power" })), "high");
  assert.equal(cageLook(optic({ verdict: "to-confirm" })), "confirm");
  assert.equal(cageLook(optic({ watts: 20, verdict: "rejected", powered: false })), "rejected");
  // Low line, supply pulled: accepted optics with the switch dark.
  assert.equal(cageLook(optic({ powered: false, linkUp: false })), "dark");
  // A refused optic stays refused when the switch is dark.
  assert.equal(cageLook(optic({ verdict: "rejected", powered: false })), "rejected");
  assert.equal(cageLook(optic({ watts: 0, verdict: "empty", powered: false })), "empty");
});

test("load is watts against the cage's own ceiling", () => {
  assert.equal(loadRatio(optic({})), 1);
  assert.equal(loadRatio(optic({ watts: 20, ceilingWatts: 20 })), 1);
  assert.ok(Math.abs(loadRatio(optic({ watts: 20, ceilingWatts: 15 })) - 4 / 3) < 1e-12);
  assert.equal(loadRatio(optic({ watts: 10, ceilingWatts: 15 })) < 1, true);
  assert.ok(loadOpacity(optic({ watts: 10 })) < loadOpacity(optic({})));
  assert.ok(Math.abs(loadOpacity(optic({ watts: 20, ceilingWatts: 15 })) - 0.95) < 1e-12);
});

test("the port side is the intake only on normal airflow", () => {
  assert.equal(airRole("io-side-air", "io-to-psu"), "intake");
  assert.equal(airRole("psu-side-air", "io-to-psu"), "exhaust");
  assert.equal(airRole("io-side-air", "psu-to-io"), "exhaust");
  assert.equal(airRole("psu-side-air", "psu-to-io"), "intake");
});

test("port lists read as ranges when they are ranges", () => {
  assert.equal(portList([]), "none");
  assert.equal(portList([5]), "port 5");
  assert.equal(portList([1, 2, 3, 4]), "ports 1 to 4");
  assert.equal(portList([3, 10, 17]), "ports 3, 10, 17");
});

const full = (over: Partial<PortOptic>[] = []) =>
  Array.from({ length: 32 }, (_, i) => optic({ port: i + 1, ...(over[i] ?? {}) }));

test("the badge is the sum, and says so when nothing is checked or powered", () => {
  const unchecked = full().map((o) => ({ ...o, checked: false, powered: false, linkUp: false }));
  assert.equal(
    opticsBadge({ switchOn: false, opticsWatts: 0, opticsAskedWatts: 500, opticsOverBudget: 0, opticsToConfirm: 0, portOptics: unchecked }),
    "500 W of optics plugged, not yet checked",
  );
  assert.equal(
    opticsBadge({ switchOn: true, opticsWatts: 500, opticsAskedWatts: 500, opticsOverBudget: 0, opticsToConfirm: 0, portOptics: full() }),
    "500 W of optics powered · 0 refused",
  );
  assert.equal(
    opticsBadge({ switchOn: true, opticsWatts: 420, opticsAskedWatts: 500, opticsOverBudget: 4, opticsToConfirm: 28, portOptics: full() }),
    "420 W of optics powered · 4 refused · 28 to confirm",
  );
  assert.equal(
    opticsBadge({ switchOn: false, opticsWatts: 0, opticsAskedWatts: 500, opticsOverBudget: 0, opticsToConfirm: 0, portOptics: full() }),
    "no power: every optic is off",
  );
});

test("the screen-reader sentence names the airflow, the sum and what is refused", () => {
  const s = describePorts({
    switchOn: true, opticsWatts: 420, opticsAskedWatts: 500, opticsOverBudget: 4, opticsToConfirm: 28,
    portOptics: full(), airflow: "psu-to-io", rejectedOptics: [1, 2, 3, 4], linksUp: 28,
  });
  assert.equal(
    s,
    "32 QSFP56-DD cages, airflow PSU to I/O (reverse). 420 W of optics powered · 4 refused · " +
      "28 to confirm. Refused: ports 1 to 4. 28 links up.",
  );
});

test("a module is out only on its own fault step and only while the switch has power", () => {
  const fan = { switchOn: true, phase: "fanfault" as const, activeRegions: ["fan-1", "psu-1"] };
  assert.equal(moduleOut("fan", "fan-4", fan), true);
  assert.equal(moduleOut("fan", "fan-1", fan), false);
  assert.equal(moduleOut("supply", "psu-2", fan), false);
  const psu = { switchOn: true, phase: "psufault" as const, activeRegions: ["psu-1"] };
  assert.equal(moduleOut("supply", "psu-2", psu), true);
  assert.equal(moduleOut("supply", "psu-1", psu), false);
  // Low line: the switch is dark, so nothing is singled out.
  assert.equal(moduleOut("supply", "psu-2", { ...psu, switchOn: false, activeRegions: [] }), false);
  assert.equal(moduleOut("fan", "fan-4", null), false);
});

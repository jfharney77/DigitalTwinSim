// The lease and the evidence (DCI-341), pinned against the trace the backend
// serves (fixtures written from GET /api/anatomy and GET /api/access).
import { describe, expect, it } from "vitest";
import {
  breachTag,
  confidenceLabel,
  confidenceNotches,
  grantStep,
  grantedPillars,
  leaseBar,
  leaseLabel,
  leaseTrack,
  notchLabel,
  overlayBoxes,
  tickXs,
} from "./leaseGlyphs";
import type { StepLike } from "./leaseGlyphs";
import anatomyJson from "./fixtures/anatomy.json";
import accessJson from "./fixtures/access.json";
import type { ZeroTrustMap } from "./types";

const anatomy = anatomyJson as unknown as ZeroTrustMap;
const trace = (accessJson as unknown as { trace: (StepLike & { phase: string })[] }).trace;
const pillarIds = anatomy.regions.filter((r) => r.kind !== "policy").map((r) => r.id);
const at = (phase: string) => trace.findIndex((s) => s.phase === phase);
const notches = (phase: string) => confidenceNotches(trace, at(phase), pillarIds);

describe("confidence notches", () => {
  it("climb 45, 72, 88, each naming the pillars that joined", () => {
    expect(notches("decide").map((n) => [n.score, n.pillars])).toEqual([
      [45, ["identity", "device"]],
      [72, ["network", "visibility"]],
      [88, ["workload", "data", "automation"]],
    ]);
    expect(notches("decide").map((n) => n.all)).toEqual([false, false, true]);
    expect(notches("decide").map((n) => notchLabel(n, pillarIds.length))).toEqual([
      "45 identity, device",
      "72 network, visibility",
      "88 all 7 pillars",
    ]);
  });
  it("at context the top notch is network and visibility, and nothing is reachable", () => {
    const n = notches("context");
    expect(n[n.length - 1]).toMatchObject({ score: 72, pillars: ["network", "visibility"] });
    expect(trace[at("context")].resourcesReachable).toBe(0);
    expect(confidenceLabel(trace[at("context")])).toBe("Confidence 72 %, nothing reachable");
  });
  it("there is none before confidence rises, and a small fall adds none", () => {
    expect(notches("request")).toEqual([]);
    expect(trace[at("monitor")].trustScore).toBeLessThan(trace[at("grant")].trustScore);
    expect(notches("monitor").length).toBe(3);
  });
  it("are cleared when the lease runs out", () => {
    expect(trace[at("expire")].trustScore).toBe(0);
    for (const phase of ["expire", "breach", "contained"]) expect(notches(phase)).toEqual([]);
  });
});

describe("the lease", () => {
  it("is granted on the grant step, on the four pillars it lights", () => {
    expect(grantStep(trace)).toBe(at("grant"));
    expect(grantedPillars(trace, pillarIds)).toEqual(["identity", "device", "workload", "data"]);
  });
  it("drains 1.0, 0.4, 0.0 with 0, 25, 27 checks", () => {
    const l = (phase: string) => leaseBar(trace, at(phase))!;
    expect([l("grant").fraction, l("monitor").fraction, l("expire").fraction]).toEqual([1, 0.4, 0]);
    expect([l("grant").ticks, l("monitor").ticks, l("expire").ticks]).toEqual([0, 25, 27]);
    expect([l("grant").ttl, l("monitor").ttl, l("expire").ttl]).toEqual([300, 120, 0]);
    expect(l("monitor").ruledAt).toBe(88);
  });
  it("is checked once every 7.2 s in the 180 s of monitoring", () => {
    const l = leaseBar(trace, at("monitor"))!;
    expect(l.elapsed).toBe(180);
    expect(l.every).toBeCloseTo(7.2, 10);
    expect(leaseBar(trace, at("grant"))!.every).toBeNull();
    expect(leaseLabel(l)).toBe("Lease 120 of 300 seconds, 25 checks so far");
  });
  it("does not exist before the grant", () => {
    for (const phase of ["idle", "request", "verify", "context", "decide"]) {
      expect(leaseBar(trace, at(phase))).toBeNull();
    }
  });
  it("puts one tick per check on the spent part of the track", () => {
    const track = leaseTrack(anatomy.regions.find((r) => r.id === "identity")!);
    const l = leaseBar(trace, at("monitor"))!;
    const xs = tickXs(track, l);
    expect(xs.length).toBe(25);
    const spentEnd = track.x + track.w * 0.6;
    expect(Math.min(...xs)).toBeGreaterThan(track.x);
    expect(Math.max(...xs)).toBeLessThan(spentEnd);
    expect(tickXs(track, leaseBar(trace, at("grant"))!)).toEqual([]);
  });
});

describe("the breach badge", () => {
  it("reads the trace's own count, at breach and contained", () => {
    for (const phase of ["breach", "contained"]) {
      const s = trace[at(phase)];
      expect(breachTag(s, true, s.activeRegions.includes("network"))).toBe("inside, 0 reachable");
    }
  });
  it("is absent when nobody is inside", () => {
    const s = trace[at("context")];
    expect(breachTag(s, false, true)).toBeNull();
    expect(breachTag(trace[at("breach")], true, false)).toBeNull();
    expect(breachTag(null, true, true)).toBeNull();
  });
});

describe("no overlay is a perimeter", () => {
  it("every box at every step is under 40% of the map each way, and inside one block or beside the engine", () => {
    const policy = anatomy.regions.find((r) => r.kind === "policy")!;
    let seen = 0;
    trace.forEach((s, i) => {
      const breached = s.phase === "breach" || s.phase === "contained";
      for (const b of overlayBoxes(anatomy.regions, trace, i, breached)) {
        seen += 1;
        expect(b.w).toBeLessThan(anatomy.width * 0.4);
        expect(b.h).toBeLessThan(anatomy.height * 0.4);
        const inside = anatomy.regions.some(
          (r) => b.x >= r.x && b.y >= r.y && b.x + b.w <= r.x + r.w && b.y + b.h <= r.y + r.h,
        );
        const besideEngine = b.x >= policy.x + policy.w && b.y >= policy.y && b.y + b.h <= policy.y + policy.h;
        expect(inside || besideEngine).toBe(true);
        // Beside the engine means in the gap, not reaching the next block.
        for (const r of anatomy.regions) {
          if (!inside) expect(b.x + b.w <= r.x || b.x >= r.x + r.w || b.y + b.h <= r.y || b.y >= r.y + r.h).toBe(true);
        }
      }
    });
    // The strip on all ten steps, four bars on grant and monitor, two badges.
    expect(seen).toBe(trace.length + 4 * 2 + 2);
  });
});

import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import {
  armCells, attemptArrows, attemptLabel, attemptsSoFar, channelTarget, CHANNEL_REGION, slowPathLabel, slowPathShare,
} from "./attemptGlyphs";
import { DpuView } from "./components/DpuView";
// Saved from the engine, kept current by backend/tests/test_frontend_fixture.py.
import anatomyJson from "./fixtures/anatomy.json";
import arm from "./fixtures/arm.json";
import scenarioJson from "./fixtures/leftInDpuMode.json";
import traceJson from "./fixtures/trace.json";
import type { DpuAnatomy, TenantState } from "./types";

const map = anatomyJson as unknown as DpuAnatomy;
const trace = traceJson as unknown as TenantState[];
const open = scenarioJson as unknown as TenantState[];
const region = (id: string) => map.regions.find((r) => r.id === id)!;
const link = region("pcie-link");
const arrowsAt = (t: TenantState[], i: number) => attemptArrows(attemptsSoFar(t, i), map.regions);
const end = (a: { points: [number, number][] }) => a.points[a.points.length - 1];

describe("the arrows", () => {
  it("reach regions that exist", () => {
    for (const id of Object.values(CHANNEL_REGION)) expect(region(id)).toBeDefined();
    expect(channelTarget("rshim")).toBe("dpu-bmc");
  });
  it("number none, five, six and six at steps 8, 9, 10 and 13", () => {
    expect([8, 9, 10, 13].map((i) => arrowsAt(trace, i).length)).toEqual([0, 5, 6, 6]);
    expect(arrowsAt(trace, 9).every((a) => a.outcome === "refused" && a.now)).toBe(true);
    expect(arrowsAt(trace, 10).filter((a) => a.outcome === "dropped").map((a) => a.id)).toEqual(["forbidden-traffic"]);
    expect(arrowsAt(trace, 13).every((a) => !a.now)).toBe(true);
  });
  it("start on the host OS and stop: a refusal at the link, a drop in the pipeline", () => {
    const os = region("host-os");
    const pipe = region("hw-pipeline");
    for (const a of arrowsAt(trace, 13)) {
      expect(a.points[0][1]).toBe(os.y + os.h);
      expect(a.points[0][0]).toBeGreaterThanOrEqual(os.x);
      expect(a.points[0][0]).toBeLessThanOrEqual(os.x + os.w);
      expect(a.stopped).toBe(true);
      expect(end(a)[0]).toBe(a.outcome === "refused" ? link.x : pipe.x);
    }
  });
  it("cross to their targets when the card was never restricted", () => {
    const all = arrowsAt(open, 13);
    expect(all.filter((a) => a.outcome === "allowed")).toHaveLength(5);
    for (const a of all.filter((x) => x.outcome === "allowed")) {
      expect(a.stopped).toBe(false);
      expect(end(a)[0]).toBeGreaterThan(link.x + link.w);
    }
  });
  it("say what happened, at three reading levels", () => {
    const [first] = trace[9].attempts;
    expect([1, 2, 3, 4, 5].map((l) => attemptLabel(first, l))).toEqual([
      "new software · refused", "new software · refused", "RShim image · refused", "RShim · refused", "RShim · refused",
    ]);
  });
});

describe("the gauge and the tick", () => {
  it("fill 0, 1, 3 and 5 of 16 at steps 0, 2, 5 and 6", () => {
    expect([0, 2, 5, 6].map((i) => armCells(trace[i].dpuArmCoresBusy, arm.dpuArmCores).filter(Boolean).length)).toEqual([0, 1, 3, 5]);
    expect(armCells(5, arm.dpuArmCores)).toHaveLength(16);
    for (const s of trace.slice(6)) expect(s.dpuArmCoresBusy).toBe(5);
  });
  it("counts 51 of 1,007,001", () => {
    const last = trace[13];
    expect(slowPathLabel(last)).toBe("51 of 1,007,001 via Arm (one per new flow)");
    expect(slowPathShare(last)).toBeCloseTo(51 / 1007001, 12);
    for (const s of trace) {
      expect(slowPathLabel(s).startsWith(`${s.packetsViaArm} of `)).toBe(true);
      // the parenthesis is true: one packet through software per offloaded flow
      expect(s.packetsViaArm).toBe(s.flowsOffloaded);
    }
  });
});

describe("DpuView with the attempts", () => {
  const draw = (i: number) =>
    renderToStaticMarkup(
      createElement(DpuView, {
        anatomy: map,
        attempts: attemptsSoFar(trace, i),
        armBusy: trace[i].dpuArmCoresBusy,
        armTotal: arm.dpuArmCores,
        slowPath: trace[i],
      }),
    );
  it("draws the arrows, the gauge and the tick from the trace", () => {
    for (const s of trace) {
      const svg = draw(s.step);
      expect(svg.match(/data-attempt=/g)?.length ?? 0).toBe(attemptsSoFar(trace, s.step).length);
      expect(svg.match(/data-busy="true"/g)?.length ?? 0).toBe(s.dpuArmCoresBusy);
      expect(svg).toContain(`${s.dpuArmCoresBusy} of 16`);
      expect(svg).toContain(slowPathLabel(s));
    }
  });
});

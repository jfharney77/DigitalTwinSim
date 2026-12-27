// DCI-226, on the real trace. `fixtures/incident.json` is what the backend
// serves; backend/tests/test_timing.py fails when it goes stale.
import { describe, expect, it } from "vitest";
import fixture from "./fixtures/incident.json";
import { bracket, cells, split } from "./lossStrip";
import type { IncidentState, Timing } from "./types";

const trace = fixture.trace as unknown as IncidentState[];
const timing = fixture.timing as unknown as Timing;
const step = (phase: string) => trace.find((s) => s.phase === phase)!;
const total = cells(step("lockout").filesEncrypted);

describe("the file-loss strip", () => {
  it("fills 0, 0, 8, 32, 48, 64 cells over the first six steps", () => {
    expect(trace.slice(0, 6).map((s) => cells(s.filesEncrypted))).toEqual([0, 0, 8, 32, 48, 64]);
    expect(total).toBe(64);
  });

  it("never grows after the lockout", () => {
    for (const s of trace.slice(5)) expect(cells(s.filesEncrypted)).toBeLessThanOrEqual(total);
  });

  it("splits 48 scheduled and 16 protective from the restore on", () => {
    for (const s of trace.slice(8)) {
      expect(split(s)).toEqual({ scheduled: 48, event: 16, awaiting: 0 });
    }
    expect(split(step("lockout"))).toEqual({ scheduled: 0, event: 0, awaiting: 64 });
  });

  it("refuses counts that do not add up", () => {
    expect(() =>
      split({
        filesEncrypted: 640,
        filesRestoredFromScheduledSnapshot: 480,
        filesRestoredFromEventSnapshot: 0,
        filesAwaitingRestore: 0,
      }),
    ).toThrow();
  });
});

describe("the lag bracket", () => {
  it("is not drawn before the signal", () => {
    for (const s of trace.slice(0, 3)) expect(bracket(s.elapsedSeconds, timing)).toBeNull();
  });

  it("opens at the signal and closes at 80 s with ticks at 40 and 60", () => {
    expect(bracket(step("signal").elapsedSeconds, timing)).toMatchObject({ end: 40, closed: false });
    expect(bracket(step("snapshot").elapsedSeconds, timing)).toMatchObject({ end: 60, closed: false });
    for (const s of trace.slice(5)) {
      const b = bracket(s.elapsedSeconds, timing)!;
      expect(b.end).toBe(80);
      expect(b.closed).toBe(true);
      expect(b.ticks.map((t) => t.at)).toEqual([40, 60]);
    }
  });

  it("follows the served timing, not numbers of its own", () => {
    const later: Timing = { ...timing, t: { ...timing.t, lockout: 800 } };
    expect(bracket(5000, later)!.end).toBe(800 - timing.firstEncrypted);
  });
});

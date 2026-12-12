import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { VaultView } from "./components/VaultView";
// Saved from the engine, kept current by backend/tests/test_frontend_fixture.py.
import anatomyJson from "./fixtures/anatomy.json";
import traceJson from "./fixtures/trace.json";
import { arrowHeight, linkLane, packetGlyphs, tally } from "./linkGlyphs";
import type { SafeIdAnatomy, SignInState } from "./types";

const map = anatomyJson as unknown as SafeIdAnatomy;
const trace = traceJson as unknown as SignInState[];
const lane = linkLane(map.regions)!;
const last = trace.length - 1;

describe("the tally", () => {
  it("ends at 3 / 196 B in, 5 / 36 B out and no credential bytes", () => {
    const t = tally(trace, last);
    expect(t.commandsIn).toEqual({ messages: 3, bytes: 196 });
    expect(t.answersOut).toEqual({ messages: 5, bytes: 36 });
    expect(t.credentialsOut).toEqual({ messages: 0, bytes: 0 });
    expect(trace[last].credentialBytesCrossedToHost).toBe(t.credentialsOut.bytes);
  });
  it("sums every crossing up to the cursor", () => {
    trace.forEach((_, i) => {
      const all = trace.slice(0, i + 1).flatMap((s) => s.crossings);
      const t = tally(trace, i);
      const rows = [t.commandsIn, t.answersOut, t.credentialsOut];
      expect(rows.reduce((n, r) => n + r.messages, 0)).toBe(all.length);
      expect(rows.reduce((n, r) => n + r.bytes, 0)).toBe(all.reduce((n, c) => n + c.sizeBytes, 0));
      expect(t.heldInVault).toBe(trace[i].credentialBytesInVault);
    });
  });
  it("holds far more in the chip than ever crosses", () => {
    const peak = Math.max(...trace.map((s) => s.credentialBytesInVault));
    const t = tally(trace, last);
    expect(peak).toBe(93248);
    expect(Math.floor(peak / (t.commandsIn.bytes + t.answersOut.bytes))).toBe(401);
  });
});

describe("the arrows", () => {
  it("are one per crossing, pointing the way the engine says", () => {
    for (const s of trace) {
      const got = packetGlyphs(s.crossings, lane);
      expect(got.map((p) => [p.toVault ? "to-vault" : "to-host", p.bytes])).toEqual(
        s.crossings.map((c) => [c.direction, c.sizeBytes]),
      );
      for (const p of got) expect(p.x2 > p.x1).toBe(p.toVault);
    }
  });
  it("point both ways at step 1 and do not overlap", () => {
    const [a, b] = packetGlyphs(trace[1].crossings, lane);
    expect([a.toVault, b.toVault]).toEqual([true, false]);
    expect(b.y - b.h / 2).toBeGreaterThan(a.y + a.h / 2);
  });
  it("grow with the bytes", () => {
    const sizes = [4, 8, 64, 68].map(arrowHeight);
    expect([...sizes].sort((x, y) => x - y)).toEqual(sizes);
    expect(new Set(sizes).size).toBe(4);
  });
});

describe("VaultView with the traffic", () => {
  const draw = (i: number) =>
    renderToStaticMarkup(
      createElement(VaultView, {
        anatomy: map,
        crossings: trace[i].crossings,
        tally: tally(trace, i),
        compromised: trace[i].hostCompromised,
      }),
    );
  it("draws arrows only on steps with crossings, and the empty credential row on every step", () => {
    trace.forEach((s, i) => {
      const svg = draw(i);
      expect(svg.match(/data-packet=/g)?.length ?? 0).toBe(s.crossings.length);
      expect(svg).toContain("credentials out · 0 messages · 0 B");
      expect(svg).not.toContain('data-tally-bar="credentials out"');
    });
  });
  it("marks commands from a compromised host", () => {
    const i = trace.findIndex((s) => s.phase === "limits");
    expect(draw(i)).toContain('data-hostile="true"');
    expect(draw(1)).not.toContain('data-hostile="true"');
    expect(draw(i)).toContain("held in the chip: 1,088 bytes");
  });
});

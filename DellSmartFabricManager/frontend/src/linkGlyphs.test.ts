import { describe, expect, it } from "vitest";
import saved from "./fixtures/map.json";
import {
  blueprintNotches,
  fillNote,
  linkGlyphs,
  notchLabel,
  oneSpineLeaves,
  onlySpine,
  readingIsStale,
} from "./linkGlyphs";
import type { IntentState, LinkState } from "./types";

// The default trace and the hand-fix scenario's link tables, as the backend
// serves them; backend/tests/test_frontend_fixture.py keeps the file equal to
// the engine.
const fixture = saved as unknown as {
  trace: IntentState[];
  drift: {
    links: LinkState[];
    portLink: string;
    portState: "up" | "flapping" | "shut";
    leavesOneFailureFromIsolation: number;
  }[];
};
const trace = fixture.trace;

describe("linkGlyphs on the default trace", () => {
  it("draws a ghost on the recable step only, for the two moved cables", () => {
    const ghosts = trace.map((s) => linkGlyphs(s.links).filter((g) => g.ghost !== null));
    expect(ghosts.map((g) => g.length)).toEqual([0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0]);
    expect(trace[6].phase).toBe("recable");
    expect(
      ghosts[6].map((g) => [g.leaf, g.leafPort, g.ghost, g.real.spine, g.real.port, g.real.tone]),
    ).toEqual([
      ["leaf-3", "Eth1/2", { spine: "spine-1", port: "Eth1/4" }, "spine-2", "Eth1/3", "unverified"],
      ["leaf-4", "Eth1/1", { spine: "spine-2", port: "Eth1/3" }, "spine-1", "Eth1/4", "unverified"],
    ]);
  });

  it("counts as many ghosts as links whose reading names another end", () => {
    for (const s of trace) {
      const differing = s.links.filter(
        (l) =>
          l.observedSpine !== null &&
          `${l.observedSpine} ${l.observedPort}` !== `${l.cabledSpine} ${l.cabledPort}`,
      );
      expect(linkGlyphs(s.links).filter((g) => g.ghost).length).toBe(differing.length);
      expect(s.links.filter(readingIsStale).length).toBe(differing.length);
    }
  });

  it("never draws a red cable at a port the blueprint assigns it", () => {
    for (const s of trace) {
      const byId = new Map(s.links.map((l) => [l.id, l]));
      for (const g of linkGlyphs(s.links)) {
        const l = byId.get(g.id)!;
        const correct = g.real.spine === l.blueprintSpine && g.real.port === l.blueprintPort;
        if (g.real.tone === "mismatch") expect(correct).toBe(false);
        // A ghost is red too: it must sit where the cable is not.
        if (g.ghost) {
          expect(`${g.ghost.spine} ${g.ghost.port}`).not.toBe(`${g.real.spine} ${g.real.port}`);
          expect(`${g.ghost.spine} ${g.ghost.port}`).not.toBe(`${l.blueprintSpine} ${l.blueprintPort}`);
        }
      }
    }
    // Before the change the recable step drew two: status is still "mismatch"
    // on cables that are where the blueprint wants them.
    const redAtCorrect = trace[6].links.filter(
      (l) =>
        l.status === "mismatch" &&
        l.cabledSpine === l.blueprintSpine &&
        l.cabledPort === l.blueprintPort,
    );
    expect(redAtCorrect.map((l) => l.id)).toEqual(["l3-s2", "l4-s1"]);
  });

  it("keeps today's tone wherever the reading agrees with the cable", () => {
    const tones = (step: number) => linkGlyphs(trace[step].links).map((g) => g.real.tone);
    expect(new Set(tones(0))).toEqual(new Set(["unread"]));
    expect(tones(5).filter((t) => t === "mismatch").length).toBe(2);
    expect(tones(5).filter((t) => t === "match").length).toBe(6);
    expect(tones(6).filter((t) => t === "unverified").length).toBe(2);
    expect(tones(6).filter((t) => t === "match").length).toBe(6);
    expect(new Set(tones(7))).toEqual(new Set(["match"]));
    expect(new Set(tones(9))).toEqual(new Set(["traffic"]));
  });
});

describe("blueprintNotches", () => {
  it("is one tick per link and eight distinct spine ports, the same on every step", () => {
    const first = blueprintNotches(trace[0].links);
    expect(first.length).toBe(8);
    expect(new Set(first.map((n) => `${n.spine} ${n.port}`)).size).toBe(8);
    for (const s of trace) expect(blueprintNotches(s.links)).toEqual(first);
    expect(first.filter((n) => n.spine === "spine-1").map((n) => notchLabel(n.leaf))).toEqual([
      "L1", "L2", "L3", "L4",
    ]);
  });

  it("is missed by the two crossed cables until they are moved", () => {
    const misses = (step: number) =>
      trace[step].links
        .filter((l) => {
          const notch = blueprintNotches(trace[step].links).find(
            (n) => n.spine === l.cabledSpine && n.port === l.cabledPort,
          );
          return notch?.leaf !== l.leaf;
        })
        .map((l) => l.id);
    expect(misses(5)).toEqual(["l3-s2", "l4-s1"]);
    expect(misses(6)).toEqual([]);
  });
});

describe("oneSpineLeaves", () => {
  it("equals leavesOneFailureFromIsolation on all eleven steps", () => {
    expect(trace.map((s) => oneSpineLeaves(s.links).length)).toEqual(
      trace.map((s) => s.leavesOneFailureFromIsolation),
    );
    expect(trace.map((s) => s.leavesOneFailureFromIsolation)).toEqual([2, 2, 2, 2, 2, 2, 0, 0, 0, 0, 0]);
    expect(oneSpineLeaves(trace[0].links)).toEqual(["leaf-3", "leaf-4"]);
    expect(onlySpine(trace[0].links, "leaf-3")).toBe("spine-1");
    expect(onlySpine(trace[0].links, "leaf-4")).toBe("spine-2");
    expect(onlySpine(trace[0].links, "leaf-1")).toBeNull();
  });

  it("is read from the cables, not from the manager's reading", () => {
    // On the recable step the reading still shows the crossed pair.
    const read = trace[6].links.map((l) => ({
      ...l,
      cabledSpine: l.observedSpine as string,
      cabledPort: l.observedPort as string,
    }));
    expect(oneSpineLeaves(read)).toEqual(["leaf-3", "leaf-4"]);
    expect(oneSpineLeaves(trace[6].links)).toEqual([]);
  });

  it("equals the hand-fix scenario's count when the shut port is left out", () => {
    for (const d of fixture.drift) {
      const down = d.portState === "shut" ? d.portLink : null;
      expect(oneSpineLeaves(d.links, down).length).toBe(d.leavesOneFailureFromIsolation);
      expect(linkGlyphs(d.links).filter((g) => g.ghost).length).toBe(0);
    }
    const shut = fixture.drift.find((d) => d.portState === "shut")!;
    expect(oneSpineLeaves(shut.links, shut.portLink)).toEqual(["leaf-2"]);
    expect(onlySpine(shut.links, "leaf-2", shut.portLink)).toBe("spine-2");
  });
});

describe("fillNote", () => {
  it("fills the placeholders it is given and leaves the rest", () => {
    expect(fillNote("{leaf} {leafPort}: at {spine}", { leaf: "leaf 3", leafPort: "Eth1/2" })).toBe(
      "leaf 3 Eth1/2: at {spine}",
    );
  });
});

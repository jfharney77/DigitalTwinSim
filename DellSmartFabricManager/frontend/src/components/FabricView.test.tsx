import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type { FabricAnatomy, IntentState, LinkState } from "../types";
import baseline from "../fixtures/fabricview_baseline.json";
import saved from "../fixtures/map.json";
import { FabricView } from "./FabricView";

// DCI-351's default-unchanged check. fabricview_baseline.json holds the
// SHA-256 of the SVG FabricView drew BEFORE the reading marks were added, for
// every way the app called it then: the blueprint (no link table), each of the
// eleven steps of the default trace, and the hand-fix scenario's link tables
// with its port fault. Without the new `reading` prop the component must still
// draw those bytes. The file was written once, on 2026-12-18, by this same
// `cases()` run against the component as it stood before the change, and is
// never regenerated from the current component.

const fixture = saved as unknown as {
  anatomy: FabricAnatomy;
  trace: IntentState[];
  drift: { links: LinkState[]; portLink: string; portState: "up" | "flapping" | "shut" }[];
};

async function sha(text: string): Promise<string> {
  const digest = await globalThis.crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function cases(): Record<string, string> {
  const out: Record<string, string> = {};
  const { anatomy, trace } = fixture;
  const driftLinks = fixture.drift.map((d) => d.links);
  out["blueprint"] = renderToStaticMarkup(<FabricView anatomy={anatomy} />);
  for (const s of trace) {
    out[`step-${s.step}`] = renderToStaticMarkup(
      <FabricView
        anatomy={anatomy}
        active={new Set(s.activeRegions)}
        selected={s.step === 5 ? "leaf-3" : null}
        links={s.links}
      />,
    );
  }
  driftLinks.forEach((links, i) => {
    const state = (["up", "flapping", "shut"] as const)[i % 3];
    out[`drift-${i}-${state}`] = renderToStaticMarkup(
      <FabricView anatomy={anatomy} links={links} port={{ link: "l2-s1", state }} />,
    );
  });
  return out;
}

describe("FabricView without the reading prop", () => {
  it("draws the same SVG, byte for byte, as before DCI-351", async () => {
    const now: Record<string, { sha256: string; bytes: number }> = {};
    for (const [k, v] of Object.entries(cases())) {
      now[k] = { sha256: await sha(v), bytes: v.length };
    }
    expect(now).toEqual(baseline);
    expect(Object.keys(now).length).toBe(1 + 11 + 8);
  });
});

// DCI-146: the gate, as layout. Three layers RackView draws over the rack map
// from numbers every trace step already carries: a rung per tray coolant
// branch on the manifold, four GPU pips in each drawn tray, and one seal
// across the NVLink switch trays. Pure: state and anatomy in, plain data out,
// in the anatomy's own units (RackView adds its margin).
//
// Branch numbers 1 to 4 are the drawn trays and 5 to 18 the trays the map
// does not draw. That order is this drawing's, not Dell's or NVIDIA's.
import type { PowerOnState, RackAnatomy, RackRegion } from "./types";

export const BRANCHES = 18; // tray coolant branches, one per compute tray
export const GPUS_PER_TRAY = 4; // Blackwell GPUs in a GB200 compute tray
export const DOMAIN_GPUS = BRANCHES * GPUS_PER_TRAY; // 72

// Only the fields the layers read, so a saved step needs nothing else.
export type GateState = Pick<
  PowerOnState,
  "branchesVerified" | "gpusPowered" | "gpusInDomain" | "failedRegions"
>;
export type GateAnatomy = {
  regions: Pick<RackRegion, "id" | "kind" | "x" | "y" | "w" | "h">[];
};
// RackAnatomy satisfies GateAnatomy; this line fails the build if it stops.
export type _AnatomyFits = RackAnatomy extends GateAnatomy ? true : never;

export type RungState = "unverified" | "verified" | "faulted";
export type Rung = {
  branch: number;
  drawnTray: string | null;
  state: RungState;
  x: number;
  y: number;
};
export type Pip = {
  tray: string;
  slot: 0 | 1 | 2 | 3;
  lit: boolean;
  x: number;
  y: number;
};
export type Seal = {
  closed: boolean;
  label: string;
  x0: number;
  x1: number;
  y: number;
};

function region(a: GateAnatomy, id: string) {
  const r = a.regions.find((q) => q.id === id);
  if (!r) throw new Error(`rackGlyphs: the anatomy has no region "${id}"`);
  return r;
}

/** The drawn compute trays, top to bottom: "t1" for the region "gpu-t1". */
export function drawnTrays(a: GateAnatomy): string[] {
  return a.regions
    .filter((r) => r.id.startsWith("gpu-"))
    .sort((p, q) => p.y - q.y)
    .map((r) => r.id.slice("gpu-".length));
}

/** A tray is faulted when any of its regions is in the step's failed list. */
export function trayFaulted(s: GateState, tray: string): boolean {
  return s.failedRegions.some((id) => id.endsWith(`-${tray}`));
}

/** The manifold span below the last drawn tray, where branches 5 to 18 sit. */
export function restSpan(a: GateAnatomy): { x: number; y0: number; y1: number } {
  const m = region(a, "manifold");
  const trays = drawnTrays(a);
  const last = region(a, `gpu-${trays[trays.length - 1]}`);
  return { x: m.x + m.w / 2, y0: last.y + last.h, y1: m.y + m.h };
}

export function branchRungs(s: GateState, a: GateAnatomy): Rung[] {
  const m = region(a, "manifold");
  const trays = drawnTrays(a);
  const x = m.x + m.w / 2;
  const span = restSpan(a);
  const rest = BRANCHES - trays.length;
  const pitch = (span.y1 - span.y0) / (rest + 1);
  let toVerify = s.branchesVerified;
  const rungs: Rung[] = [];
  for (let k = 1; k <= BRANCHES; k++) {
    const tray = k <= trays.length ? trays[k - 1] : null;
    let y: number;
    if (tray) {
      const g = region(a, `gpu-${tray}`);
      y = g.y + g.h / 2;
    } else {
      y = span.y0 + pitch * (k - trays.length);
    }
    let state: RungState = "unverified";
    if (tray && trayFaulted(s, tray)) state = "faulted";
    else if (toVerify > 0) {
      state = "verified";
      toVerify -= 1;
    }
    rungs.push({ branch: k, drawnTray: tray, state, x, y });
  }
  if (toVerify > 0) {
    throw new Error(
      `rackGlyphs: ${s.branchesVerified} branches verified, but only ` +
        `${BRANCHES - rungs.filter((r) => r.state === "faulted").length} are not faulted`,
    );
  }
  return rungs;
}

export function gpuPips(s: GateState, a: GateAnatomy): Pip[] {
  const pips: Pip[] = [];
  for (const tray of drawnTrays(a)) {
    const g = region(a, `gpu-${tray}`);
    const lit = s.gpusPowered > 0 && !trayFaulted(s, tray);
    for (let slot = 0; slot < GPUS_PER_TRAY; slot++) {
      pips.push({
        tray,
        slot: slot as Pip["slot"],
        lit,
        x: g.x + (g.w * (slot + 0.5)) / GPUS_PER_TRAY,
        y: g.y + g.h * 0.66,
      });
    }
  }
  // The trace's own invariant (gpusPowered <= 4 x branchesVerified),
  // restricted to what is drawn: no lit pip without a verified rung.
  const verifiedDrawn = branchRungs(s, a).filter(
    (r) => r.drawnTray !== null && r.state === "verified",
  ).length;
  const litCount = pips.filter((p) => p.lit).length;
  if (litCount > GPUS_PER_TRAY * verifiedDrawn) {
    throw new Error(
      `rackGlyphs: ${litCount} drawn GPUs powered behind ${verifiedDrawn} verified drawn branches`,
    );
  }
  return pips;
}

export function domainSeal(s: GateState, a: GateAnatomy): Seal {
  // 0 or 72 and nothing between. A trace with a partial domain needs a
  // second seal, not half of this one, so it fails here.
  if (s.gpusInDomain !== 0 && s.gpusInDomain !== DOMAIN_GPUS) {
    throw new Error(
      `rackGlyphs: ${s.gpusInDomain} GPUs in the domain; the seal draws 0 or ${DOMAIN_GPUS}`,
    );
  }
  const sw = a.regions.filter((r) => r.kind === "nvswitch");
  if (sw.length === 0) throw new Error("rackGlyphs: the anatomy has no NVLink switch region");
  const closed = s.gpusInDomain === DOMAIN_GPUS;
  return {
    closed,
    label: closed ? `${DOMAIN_GPUS} GPUs, one domain` : "0 in the domain",
    x0: Math.min(...sw.map((r) => r.x)),
    x1: Math.max(...sw.map((r) => r.x + r.w)),
    y: Math.min(...sw.map((r) => r.y)),
  };
}

// DCI-160: where the data lives and which door the hosts use, as layout.
// Three layers ChassisView draws over the cluster map from one trace step:
// a gauge in each drive bay for the share of the estate's volumes resident
// there, the host paths to the front-end ports that serve those volumes (two
// while the volumes are split across the appliances), and a strip under the
// cluster network for served IOPS against the trace's floor. Pure: state and anatomy
// in, plain data out, in the anatomy's own units (ChassisView adds its
// margin).
//
// The share moved is the engine's `dataOnElitePct`, which assumes a constant
// copy rate on the trace's illustrative clock. It is not a measured migration.
import type { ChassisAnatomy, ChassisRegion, JoinState } from "./types";

// The floor served IOPS is held above, as a fraction of the baseline. It
// mirrors SERVICE_FLOOR_PCT in backend/app/engine.py (illustrative: the
// trace's own design rule); the saved fixture carries the engine's value and
// the tests compare the two.
export const FLOOR_FRACTION = 0.85;

// Only the fields the layers read, so a saved step needs nothing else.
export type GlyphState = Pick<
  JoinState,
  "phase" | "iopsThousands" | "downtimeSeconds" | "dataOnElitePct" | "servedByElitePct"
>;
export type GlyphRegion = Pick<ChassisRegion, "id" | "x" | "y" | "w" | "h">;
export type GlyphAnatomy = { regions: GlyphRegion[] };
// ChassisAnatomy satisfies GlyphAnatomy; this line fails the build if it stops.
export type _AnatomyFits = ChassisAnatomy extends GlyphAnatomy ? true : never;

export type Box = { x: number; y: number; w: number; h: number };
export type Side = "prior" | "elite";

const GAUGE_INSET = 0.8; // from the bay's right, top and bottom edges
const GAUGE_W = 1.8;

/** The gauge in one bay: a track down its right side and a fill that rises
 *  from the bottom to `pct` percent of the track. */
export function bayFill(pct: number, region: GlyphRegion): { pct: number; track: Box; fill: Box } {
  const p = Math.min(100, Math.max(0, pct));
  const track = {
    x: region.x + region.w - GAUGE_INSET - GAUGE_W,
    y: region.y + GAUGE_INSET,
    w: GAUGE_W,
    h: region.h - 2 * GAUGE_INSET,
  };
  const h = (track.h * p) / 100;
  return { pct: p, track, fill: { x: track.x, y: track.y + track.h - h, w: track.w, h } };
}

export type BayGlyph = {
  side: Side;
  regionId: string;
  pct: number;
  track: Box;
  fill: Box;
  /** "data 34 %", drawn in the gap between the two appliances. */
  caption: string;
  captionAt: { x: number; y: number };
  /** The prior bay after the move: lit again for its second job, still empty
   *  of the migrated estate. Drawn as a separate label beside the caption. */
  repurposed: boolean;
  repurposedAt: { x: number; y: number };
  title: string;
};

const ASSUMPTION =
  "Drawn from the trace's clock at a constant copy rate, not from a measured migration.";

function find(anatomy: GlyphAnatomy, id: string): GlyphRegion | null {
  return anatomy.regions.find((r) => r.id === id) ?? null;
}

/** Both bays' gauges. The two shares always sum to 100. */
export function bayFills(state: GlyphState, anatomy: GlyphAnatomy): BayGlyph[] {
  const prior = find(anatomy, "prior-bay");
  const elite = find(anatomy, "elite-bay");
  if (!prior || !elite) return [];
  const onElite = Math.min(100, Math.max(0, state.dataOnElitePct));
  const repurposed = state.phase === "repurpose" || state.phase === "elite";
  const priorY = prior.y + prior.h + 2.3;
  const eliteY = elite.y - 1.2;
  return [
    {
      side: "prior",
      regionId: prior.id,
      ...bayFill(100 - onElite, prior),
      caption: `data ${100 - onElite} %`,
      captionAt: { x: prior.x, y: priorY },
      repurposed,
      repurposedAt: { x: prior.x + 8.2, y: priorY },
      title:
        `Prior bay: ${100 - onElite} % of the estate's volumes. ` +
        (repurposed
          ? "The bay is lit for its second job (snapshots, test and development); the migrated data did not come back. "
          : "") +
        ASSUMPTION,
    },
    {
      side: "elite",
      regionId: elite.id,
      ...bayFill(onElite, elite),
      caption: `data ${onElite} %`,
      captionAt: { x: elite.x, y: eliteY },
      repurposed: false,
      repurposedAt: { x: elite.x, y: eliteY },
      title: `Elite bay: ${onElite} % of the estate's volumes. ${ASSUMPTION}`,
    },
  ];
}

export type HostArrow = {
  target: Side;
  /** serving: production I/O uses these ports. standby: hosts are mapped to
   *  them and no volume is behind them yet. */
  mode: "serving" | "standby";
  /** The ports the arrow ends at. */
  portIds: [string, string];
  /** Corner points of the path, from the hosts tab to the ports. */
  points: [number, number][];
  /** One arrowhead into each node's ports: tip position and direction. */
  heads: { x: number; y: number; dir: "up" | "down" }[];
  label: string;
  labelAt: { x: number; y: number };
};
export type HostGlyph = { tab: Box; arrows: HostArrow[] };

const TAB_H = 3.4;
const HEAD_SPREAD = 2; // each arrowhead's offset from the ports' centre line

// The clear column just right of a bay: half way to the nearest region that
// shares the bay's rows.
function channelX(bay: GlyphRegion, anatomy: GlyphAnatomy): number {
  const right = bay.x + bay.w;
  const next = anatomy.regions
    .filter((r) => r.id !== bay.id && r.x >= right && r.y < bay.y + bay.h && r.y + r.h > bay.y)
    .reduce((min, r) => Math.min(min, r.x), right + 2);
  return (right + next) / 2;
}

function arrowTo(
  target: Side,
  mode: HostArrow["mode"],
  label: string,
  tab: Box,
  anatomy: GlyphAnatomy,
): HostArrow | null {
  const bay = find(anatomy, `${target}-bay`);
  const a = find(anatomy, `${target}-io-a`);
  const b = find(anatomy, `${target}-io-b`);
  if (!bay || !a || !b) return null;
  // The path leaves the tab, runs along the bay's right edge, then along the
  // gap between node A's row and node B's, and ends between the two port
  // blocks with one head into each.
  const startY = tab.y + tab.h / 2 + (target === "prior" ? -0.9 : 0.9);
  const cx = channelX(bay, anatomy);
  const gapY = (a.y + a.h + b.y) / 2;
  const portX = a.x + a.w / 2;
  return {
    target,
    mode,
    portIds: [a.id, b.id],
    points: [
      [tab.x + tab.w, startY],
      [cx, startY],
      [cx, gapY],
      [portX + HEAD_SPREAD, gapY],
    ],
    heads: [
      { x: portX - HEAD_SPREAD, y: a.y + a.h, dir: "up" },
      { x: portX + HEAD_SPREAD, y: b.y, dir: "down" },
    ],
    label,
    labelAt: { x: portX + HEAD_SPREAD + 1.4, y: gapY + 0.45 },
  };
}

/** The hosts tab at the map's left edge, and the paths to the ports that
 *  serve volumes. A volume is served by the appliance that holds it, so while
 *  the volumes are split there are two serving paths, each labelled with its
 *  share. On the step that brings up the cluster network the Elite's path is
 *  drawn standing by: hosts are mapped to both appliances before the first
 *  volume moves. The prior ports lighting for the second job is not a host
 *  path. */
export function hostArrows(state: GlyphState, anatomy: GlyphAnatomy): HostGlyph | null {
  const prior = find(anatomy, "prior-bay");
  const elite = find(anatomy, "elite-bay");
  if (!prior || !elite) return null;
  const gapTop = prior.y + prior.h;
  const gapBottom = elite.y;
  const tab: Box = {
    x: Math.min(prior.x, elite.x),
    y: (gapTop + gapBottom) / 2 - TAB_H / 2,
    w: Math.min(prior.w, elite.w) - 0.5,
    h: TAB_H,
  };
  const served = `${state.iopsThousands}K IOPS`;
  const onElite = state.servedByElitePct;
  const arrows: (HostArrow | null)[] = [];
  if (onElite <= 0) {
    arrows.push(arrowTo("prior", "serving", served, tab, anatomy));
    if (state.phase === "mesh") {
      arrows.push(arrowTo("elite", "standby", "mapped, standby", tab, anatomy));
    }
  } else if (onElite >= 100) {
    arrows.push(arrowTo("elite", "serving", served, tab, anatomy));
  } else {
    arrows.push(arrowTo("prior", "serving", `${100 - onElite} % of volumes`, tab, anatomy));
    arrows.push(arrowTo("elite", "serving", `${onElite} % of volumes`, tab, anatomy));
  }
  return { tab, arrows: arrows.filter((x): x is HostArrow => x !== null) };
}

export type FloorStrip = {
  /** Served IOPS over the baseline: 1.13 part-way, 3.04 once released. */
  fraction: number;
  /** The part of the 0-to-baseline bar that is filled, 0 to 1. */
  fill: number;
  /** Where the floor tick sits on that bar, 0 to 1. */
  tick: number;
  aboveFloor: boolean;
  /** "92 %" up to the baseline; "100 %" once the bar is full. */
  pctLabel: string;
  /** "×3.0" when service exceeds the baseline, else null. The extension it
   *  labels is not drawn to scale. */
  overflow: string | null;
};

/** Served IOPS as a fraction of the baseline, with the floor tick. */
export function floorStrip(iops: number, base: number, floor: number = FLOOR_FRACTION): FloorStrip {
  const fraction = base > 0 ? iops / base : 0;
  return {
    fraction,
    fill: Math.min(1, Math.max(0, fraction)),
    tick: floor,
    aboveFloor: fraction >= floor,
    pctLabel: `${Math.round(Math.min(1, fraction) * 100)} %`,
    overflow: fraction > 1 ? `×${fraction.toFixed(1)}` : null,
  };
}

export type StripLayout = {
  /** Right edge of the "served 92 %" caption. */
  captionX: number;
  /** The 0-to-baseline bar. */
  bar: Box;
  /** The extension past the baseline, drawn only on overflow. */
  extension: Box;
  overflowLabelX: number;
  /** Right edge of the "downtime 0 s" seal. */
  sealX: number;
  /** Baseline of the one text line the bar shares. */
  textY: number;
  /** Baseline of the tick's own label, under the bar. */
  tickLabelY: number;
};

/** Where the strip sits: the clear band between the cluster network and the
 *  Elite's nodes, across the network's own width. */
export function stripLayout(anatomy: GlyphAnatomy): StripLayout | null {
  const mesh = find(anatomy, "cluster-mesh");
  if (!mesh) return null;
  const y = mesh.y + mesh.h + 0.8;
  const bar = { x: mesh.x + 18, y, w: 30, h: 1.2 };
  return {
    captionX: bar.x - 1,
    bar,
    extension: { x: bar.x + bar.w + 0.7, y, w: 6, h: bar.h },
    overflowLabelX: bar.x + bar.w + 7.3,
    sealX: mesh.x + mesh.w,
    textY: y + 1.1,
    tickLabelY: y + 3,
  };
}

/** The three layers in one sentence each, for the line under the map and for
 *  a screen reader: the drawing's facts without its geometry. */
export function readout(state: GlyphState, base: number): string {
  const onElite = state.dataOnElitePct;
  const strip = floorStrip(state.iopsThousands, base);
  const where =
    onElite === 0
      ? "All of the estate's volumes are on the prior array"
      : onElite === 100
        ? "All of the estate's volumes are on the Elite"
        : `${onElite} % of the estate's volumes are on the Elite and ${100 - onElite} % are still on the prior array`;
  const onPrior = 100 - state.servedByElitePct;
  const door =
    state.servedByElitePct >= 100
      ? "Hosts are served through the Elite's ports"
      : state.servedByElitePct > 0
        ? `Hosts reach each volume on the appliance that holds it: ${state.servedByElitePct} % through the Elite's ports, ${onPrior} % through the prior array's`
        : state.phase === "mesh"
          ? "Hosts are served through the prior array's ports and are now mapped to the Elite's as well"
          : "Hosts are served through the prior array's ports";
  const served = strip.overflow
    ? `Served IOPS is ${strip.overflow} the baseline`
    : `Served IOPS is ${strip.pctLabel} of the baseline, above the ${Math.round(strip.tick * 100)} % floor`;
  const second =
    state.phase === "repurpose" || state.phase === "elite"
      ? " The prior array is repurposed; the migrated data did not go back."
      : "";
  return `${where}. ${door}. ${served}; downtime ${state.downtimeSeconds} s.${second}`;
}

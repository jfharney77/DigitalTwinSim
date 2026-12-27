// DCI-370: what the index cannot see, as arithmetic the map can draw.
//
// The engine's counter is fleet-wide: change rate x index age. The same
// product per cluster says where the missing changes are. Everything here is
// computed from what /api/index already serves (the ledger's rates and first
// build minutes, each step's index age); the backend's tests keep
// test/fixtures/unseen.json equal to the engine, and test/blindWedges.test.ts
// checks this file against it. The change rates and the export rate are the
// twin's illustrative values, not Dell figures.
//
// Pure: no React, no DOM.

export interface WedgeCluster {
  id: string;
  name: string;
  site: string;
  namespaceRegionId: string;
  baselineMinutes: number;
  changesPerMinuteK: number;
}

export interface WedgeStep {
  phase: string;
  indexAgeMinutes: number | null;
}

export interface Wedge {
  clusterId: string;
  name: string;
  site: string;
  regionId: string;
  // Thousands of changes on this cluster that the index does not hold.
  unseenK: number;
  // Share of the full wedge's area, 0 to 1, on the scale shared by the trace.
  area: number;
  // Side of the wedge as a share of the full wedge's side: sqrt(area), so
  // the drawn area, not the height, is what follows the count.
  side: number;
  // Holds more than every other cluster, and something.
  largest: boolean;
}

export interface BuildBar {
  clusterId: string;
  name: string;
  site: string;
  minutes: number;
  // Share of the slowest cluster's bar, 0 to 1.
  share: number;
  // The first build ends when this one does.
  slowest: boolean;
}

export const unseenK = (c: WedgeCluster, ageMinutes: number | null): number =>
  ageMinutes === null ? 0 : c.changesPerMinuteK * ageMinutes;

export const fleetUnseenK = (clusters: WedgeCluster[], ageMinutes: number | null): number =>
  clusters.reduce((sum, c) => sum + unseenK(c, ageMinutes), 0);

/** The oldest the index gets in this trace, in minutes (0 if it never exists). */
export function oldestAge(trace: WedgeStep[]): number {
  return trace.reduce((m, s) => Math.max(m, s.indexAgeMinutes ?? 0), 0);
}

/** The youngest the index gets: one cycle's transfer time. Null if no index. */
export function youngestAge(trace: WedgeStep[]): number | null {
  const ages = trace.flatMap((s) => (s.indexAgeMinutes === null ? [] : [s.indexAgeMinutes]));
  return ages.length ? Math.min(...ages) : null;
}

/** The full wedge: the most any one cluster holds unseen at any step. */
export function fullWedgeK(clusters: WedgeCluster[], trace: WedgeStep[]): number {
  const oldest = oldestAge(trace);
  return clusters.reduce((m, c) => Math.max(m, unseenK(c, oldest)), 0);
}

export function wedges(
  clusters: WedgeCluster[],
  trace: WedgeStep[],
  ageMinutes: number | null,
): Wedge[] {
  const full = fullWedgeK(clusters, trace);
  const values = clusters.map((c) => unseenK(c, ageMinutes));
  const top = Math.max(0, ...values);
  const alone = values.filter((v) => v === top).length === 1;
  return clusters.map((c, i) => {
    const area = full > 0 ? Math.min(1, values[i] / full) : 0;
    return {
      clusterId: c.id,
      name: c.name,
      site: c.site,
      regionId: c.namespaceRegionId,
      unseenK: values[i],
      area,
      side: Math.sqrt(area),
      largest: top > 0 && alone && values[i] === top,
    };
  });
}

/** The first build, one bar per cluster; the longest sets the wait. */
export function buildBars(clusters: WedgeCluster[]): BuildBar[] {
  const longest = Math.max(0, ...clusters.map((c) => c.baselineMinutes));
  return clusters.map((c) => ({
    clusterId: c.id,
    name: c.name,
    site: c.site,
    minutes: c.baselineMinutes,
    share: longest > 0 ? c.baselineMinutes / longest : 0,
    slowest: longest > 0 && c.baselineMinutes === longest,
  }));
}

/** The bars belong to the steps where the first build is what is happening. */
export const showsFirstBuild = (phase: string): boolean => phase === "baseline";

export const DIAL_MINUTES = 60;

/** Share of one turn of the age clock, 0 to 1. One turn is an hour. */
export function dialTurn(ageMinutes: number | null): number {
  if (ageMinutes === null) return 0;
  return Math.min(1, Math.max(0, ageMinutes / DIAL_MINUTES));
}

/** A point on the dial, clockwise from twelve o'clock. */
export function dialPoint(cx: number, cy: number, r: number, turn: number): [number, number] {
  const a = 2 * Math.PI * turn;
  return [cx + r * Math.sin(a), cy - r * Math.cos(a)];
}

/** SVG path for the dial's arc from twelve o'clock; a full ring past an hour. */
export function dialArc(cx: number, cy: number, r: number, turn: number): string {
  if (turn <= 0) return "";
  if (turn >= 1) {
    return `M ${cx} ${cy - r} A ${r} ${r} 0 1 1 ${cx} ${cy + r} A ${r} ${r} 0 1 1 ${cx} ${cy - r}`;
  }
  const [x, y] = dialPoint(cx, cy, r, turn);
  return `M ${cx} ${cy - r} A ${r} ${r} 0 ${turn > 0.5 ? 1 : 0} 1 ${x.toFixed(3)} ${y.toFixed(3)}`;
}

const n = (x: number) => x.toLocaleString("en-US");

export function ageText(ageMinutes: number | null): string {
  return ageMinutes === null ? "no index yet" : `${n(ageMinutes)} min old`;
}

/** One sentence per fact, for the caption under the map and for a screen reader. */
export function blindSummary(
  clusters: WedgeCluster[],
  trace: WedgeStep[],
  step: WedgeStep,
): string[] {
  const out: string[] = [];
  const age = step.indexAgeMinutes;
  if (age === null) {
    out.push("There is no index at this step, so there is nothing for it to be behind.");
  } else {
    const ws = wedges(clusters, trace, age);
    const total = fleetUnseenK(clusters, age);
    out.push(
      `The index is ${n(age)} minutes old. Changes made since then that it cannot see: ` +
        ws.map((w) => `${w.name} ${n(w.unseenK)} thousand`).join(", ") +
        `, ${n(total)} thousand in all.`,
    );
    const top = ws.find((w) => w.largest);
    if (top) {
      out.push(
        top.unseenK * 2 > total
          ? `${top.name} holds most of what the index cannot see.`
          : `${top.name} holds more of it than any other cluster.`,
      );
    }
    const floor = youngestAge(trace);
    if (floor !== null && floor > 0) {
      out.push(`The index is never younger than ${n(floor)} minutes in this run.`);
    }
  }
  if (showsFirstBuild(step.phase)) {
    const bars = buildBars(clusters);
    const slow = bars.find((b) => b.slowest);
    out.push(
      "First build: " +
        bars.map((b) => `${b.name} ${n(b.minutes)} minutes`).join(", ") +
        (slow ? `. The slowest, ${slow.name}, sets the ${n(slow.minutes)}-minute wait.` : "."),
    );
  }
  return out;
}

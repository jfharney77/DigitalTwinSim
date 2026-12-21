// DCI-311: the arithmetic behind SledView's cage cells, lock ring and sector
// badges. Pure: no React, no DOM, so `npm test` (node --test) can run it
// against the engine's own traces (test/fixtures/cages.json).
//
// The cage order inside a region is a drawing choice (backend/app/cages.py);
// the counts are the engine's.

export type CageJob = string; // "fh-1".."fh-N", "transport" or "spare"

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Cage extends Box {
  region: string;
  index: number; // 0-based, in the region's own order
  job: CageJob;
  lit: boolean;
}

// The slice of a trace step the drawing reads.
export interface ClockState {
  frequencyLocked: boolean;
  timingLocked: boolean;
  fronthaulLinksUp: number;
  sectorsOnAir: number;
  unsyncedSectors: number;
  inHoldover?: boolean | null;
}

export const CAGE_COLS = 4;
export const CAGE_GAP = 0.4; // map units between cages
export const CAGE_ASPECT = 0.6; // height over width
const SIDE_PAD = 0.6;
const BOTTOM_PAD = 0.7;

export const isFronthaul = (job: CageJob) => job.startsWith("fh-");
export const sectorOf = (job: CageJob) => (isFronthaul(job) ? Number(job.slice(3)) : null);

/** Which cages are lit: fronthaul links come up in fill order across the
 *  regions (the order of `cageJobs`' keys), transport links in theirs, and a
 *  spare cage never. */
export function litCages(
  cageJobs: Record<string, CageJob[]>,
  fronthaulLinksUp: number,
  transportLinksUp: number,
): Record<string, boolean[]> {
  let fh = 0;
  let tr = 0;
  const out: Record<string, boolean[]> = {};
  for (const [region, jobs] of Object.entries(cageJobs)) {
    out[region] = jobs.map((job) => {
      if (isFronthaul(job)) return ++fh <= fronthaulLinksUp;
      if (job === "transport") return ++tr <= transportLinksUp;
      return false;
    });
  }
  return out;
}

/** The region's cages as a grid of four columns along its bottom edge, under
 *  the label. Coordinates are the anatomy's own. */
export function cages(
  region: Box & { id: string },
  jobs: CageJob[],
  lit: boolean[],
): Cage[] {
  const rows = Math.ceil(jobs.length / CAGE_COLS);
  const w = (region.w - 2 * SIDE_PAD - (CAGE_COLS - 1) * CAGE_GAP) / CAGE_COLS;
  const h = w * CAGE_ASPECT;
  const top = region.y + region.h - BOTTOM_PAD - rows * h - (rows - 1) * CAGE_GAP;
  return jobs.map((job, i) => ({
    region: region.id,
    index: i,
    job,
    lit: lit[i] ?? false,
    x: region.x + SIDE_PAD + (i % CAGE_COLS) * (w + CAGE_GAP),
    y: top + Math.floor(i / CAGE_COLS) * (h + CAGE_GAP),
    w,
    h,
  }));
}

export type Ties = "none" | "transport" | "fronthaul" | "all";

export interface Ring {
  // 0 open, 0.5 the SyncE half closed, 1 both halves closed (PTP too).
  arc: 0 | 0.5 | 1;
  // True while the sled's own oscillator is carrying the time: the open
  // part of the ring is drawn as held, not as missing.
  holdover: boolean;
  ties: Ties;
}

export function ring(s: ClockState): Ring {
  const arc = s.timingLocked ? 1 : s.frequencyLocked ? 0.5 : 0;
  const holdover = !s.timingLocked && s.inHoldover === true;
  // Time reaches the sled over the transport links while SyncE is locked; the
  // sled hands time to the radios once their links are up and it has a time
  // to hand out (locked, or held by its oscillator).
  const transport = s.frequencyLocked;
  const fronthaul = s.fronthaulLinksUp > 0 && (s.timingLocked || holdover);
  const ties: Ties = transport && fronthaul ? "all" : transport ? "transport" : fronthaul ? "fronthaul" : "none";
  return { arc, holdover, ties };
}

export type BadgeLook = "off" | "on-air" | "holding" | "unsynced";

export interface Badge {
  sector: number;
  onAir: boolean;
  unsynced: boolean;
  look: BadgeLook;
}

/** One badge per sector. The look is drawn from the ring: a sector on air
 *  with the ring not closed and no oscillator holding it is unsynced, whatever
 *  the trace's own counter says. */
export function badges(s: ClockState, sectors: number): Badge[] {
  const r = ring(s);
  return Array.from({ length: sectors }, (_, i) => {
    const sector = i + 1;
    const onAir = sector <= s.sectorsOnAir;
    const unsynced = onAir && (sector <= s.unsyncedSectors || (r.arc < 1 && !r.holdover));
    const look: BadgeLook = !onAir ? "off" : unsynced ? "unsynced" : r.arc < 1 ? "holding" : "on-air";
    return { sector, onAir, unsynced, look };
  });
}

export const BADGE_WORDS: Record<BadgeLook, string> = {
  off: "off air",
  "on-air": "on air",
  holding: "on air, clock held",
  unsynced: "on air, unsynced",
};

/** What a screen reader hears for a port region. */
export function regionSummary(label: string, jobs: CageJob[], lit: boolean[]): string {
  const up = (pick: (job: CageJob) => boolean) => jobs.filter((j, i) => pick(j) && lit[i]).length;
  const count = (pick: (job: CageJob) => boolean) => jobs.filter(pick).length;
  const parts = [`${jobs.length} cages`];
  if (count(isFronthaul)) parts.push(`${up(isFronthaul)} of ${count(isFronthaul)} fronthaul links up`);
  const isTransport = (j: CageJob) => j === "transport";
  if (count(isTransport)) parts.push(`${up(isTransport)} of ${count(isTransport)} transport links up`);
  const spare = count((j) => j === "spare");
  if (spare) parts.push(`${spare} spare`);
  return `${label}: ${parts.join(", ")}`;
}

export function ringWords(r: Ring): string {
  const lock = r.arc === 1 ? "locked in frequency and in time" : r.arc === 0.5 ? "locked in frequency only (SyncE)" : "not locked";
  return r.holdover ? `${lock}, time held by the oscillator` : lock;
}

// Colour carries the job: a cage is too small for words. The map is drawn on
// its own dark ground in both themes, so these are fixed.
export const SECTOR_TINTS = ["#5fa8e8", "#b58be0", "#e58fb8"];
export const TRANSPORT_TINT = "#5fd0a0";
export const SPARE_TINT = "#5b6b82";
export const HOLD_TINT = "#e0b25a";
export const UNSYNCED_TINT = "#e0685a";

export function jobColour(job: CageJob): string {
  const sector = sectorOf(job);
  if (sector !== null) return SECTOR_TINTS[(sector - 1) % SECTOR_TINTS.length];
  return job === "transport" ? TRANSPORT_TINT : SPARE_TINT;
}

export function jobWords(job: CageJob): string {
  const sector = sectorOf(job);
  if (sector !== null) return `fronthaul, sector ${sector}`;
  return job === "transport" ? "transport and timing" : "spare";
}

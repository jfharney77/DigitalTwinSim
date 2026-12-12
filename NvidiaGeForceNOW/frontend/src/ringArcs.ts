// The click's lap (DCI-136): the millisecond ledger drawn as a ring round the
// map. Pure arithmetic and geometry, no React, so `node --test` can run it
// against the engine's own trace (test/ringArcs.test.ts).
//
// One lap of the ring is the closed round trip of the happy path (42,500 µs at
// the photon step). Every stage is an arc whose length, in laps, is its
// microseconds over that scale, so a longer round trip keeps going on an outer
// lap. Nothing here is a new number: every length is a trace field divided by
// a trace field. The stage split itself is the twin's illustrative split
// (NVIDIA publishes no stage breakdown), and the caption says so.

export type StageField =
  | "inputUs"
  | "uplinkUs"
  | "renderUs"
  | "encodeUs"
  | "downlinkUs"
  | "decodeUs"
  | "displayUs";

/** What the ring reads from a trace step. `StreamState` satisfies it. */
export interface LedgerState {
  inputUs: number;
  uplinkUs: number;
  renderUs: number;
  encodeUs: number;
  downlinkUs: number;
  decodeUs: number;
  displayUs: number;
  roundTripUs: number;
  networkUs: number;
  queueDelayUs: number;
  framesSent: number;
  framesPastDeadline: number;
}

/** Stage field and the region it happens in, in the engine's `_LOOP` order. */
export const STAGES: readonly (readonly [StageField, string])[] = [
  ["inputUs", "controls"],
  ["uplinkUs", "uplink"],
  ["renderUs", "gpu"],
  ["encodeUs", "encoder"],
  ["downlinkUs", "downlink"],
  ["decodeUs", "app"],
  ["displayUs", "display"],
];

/** Laps past this are not drawn; the rest is printed as a number. */
export const MAX_LAPS = 4;
/** An arc at least this share of a lap carries its time as a label. */
export const LABEL_SHARE = 0.08;
/** The late-frame tally draws one bar per frame up to this many. */
export const TALLY_BARS = 40;

// Drawing geometry, in the anatomy's own units (not physical quantities).
/** The first lap's distance outside the regions: clear of the zone outlines
 * (1.3 out) and the zone labels printed above them (up to 2.9 out). */
export const RING_INSET = 3.4;
/** Each further lap is this much further out. */
export const LAP_GAP = 1.0;
/** Corner radius of the first lap. */
export const RING_RADIUS = 3;
/** The map's margin when the ring is drawn: the plain 2.5 plus four lap widths. */
export const RING_MARGIN = 6.5;

// Colours the ring adds to the dark diagram panel. The arcs themselves take
// their region kind's colour from the shared palette.
export const RING_PANEL = "#0d1420";
export const RING_TRACK = "#3d4d66";
export const RING_LABEL = "#c8d3e2";
export const RING_DANGER = "#ff8a80";

export interface RingArc {
  stage: StageField;
  regionId: string;
  us: number;
  /** In laps from the start of the click; above 1 is on an outer lap. */
  start: number;
  end: number;
}

export interface Span {
  start: number;
  end: number;
}

const stageName = (f: StageField) => f.slice(0, -2);

/** µs as the app prints milliseconds: 42500 -> "42.5", 13000 -> "13". */
export function ms(us: number): string {
  return String(parseFloat((us / 1000).toFixed(2)));
}

/**
 * One lap, in µs: the round trip of the first step on which all seven stages
 * are non-zero (the photon step). Fixed for the whole trace so laps compare.
 * 0 when the trace never closes a round trip.
 */
export function ringScale(trace: readonly LedgerState[]): number {
  const closed = trace.find((s) => STAGES.every(([f]) => s[f] > 0));
  return closed ? closed.roundTripUs : 0;
}

/** The filled length of the ring, in laps. */
export function ringEnd(state: LedgerState, scaleUs: number): number {
  return scaleUs > 0 ? state.roundTripUs / scaleUs : 0;
}

/**
 * One arc per stage that has spent anything. Starts and ends are cumulative
 * integer microseconds over the scale, so the last arc ends at
 * `roundTripUs / scaleUs` exactly. `regionFor` renames a stage's region (the
 * local PC renders on the device's own GPU).
 */
export function ringArcs(
  state: LedgerState,
  scaleUs: number,
  regionFor: Record<string, string> = {},
): RingArc[] {
  if (scaleUs <= 0) return [];
  const arcs: RingArc[] = [];
  let spent = 0;
  for (const [stage, region] of STAGES) {
    const us = state[stage];
    if (us <= 0) continue;
    arcs.push({
      stage,
      regionId: regionFor[region] ?? region,
      us,
      start: spent / scaleUs,
      end: (spent + us) / scaleUs,
    });
    spent += us;
  }
  return arcs;
}

/** The part of a span that is drawn, or null when it is all past MAX_LAPS. */
export function drawn(span: Span, maxLaps: number = MAX_LAPS): Span | null {
  if (span.start >= maxLaps || span.end <= span.start) return null;
  return { start: span.start, end: Math.min(span.end, maxLaps) };
}

/**
 * µs of the round trip past `laps` laps: what is printed as a number instead
 * of drawn. With `laps = 1` it is the one-lap form ("+86.08 ms" at degrade).
 */
export function overrunUs(state: LedgerState, scaleUs: number, laps: number = MAX_LAPS): number {
  return Math.max(0, state.roundTripUs - laps * scaleUs);
}

/**
 * The wait in the bottleneck queue: the last `queueDelayUs` of the downlink
 * arc. The engine's downlink is propagation + transit + queue, so the wait is
 * drawn at the arc's end.
 */
export function queueArc(state: LedgerState, scaleUs: number): (Span & { us: number }) | null {
  const down = ringArcs(state, scaleUs).find((a) => a.stage === "downlinkUs");
  if (!down || state.queueDelayUs <= 0) return null;
  const us = Math.min(state.queueDelayUs, down.us);
  return { start: down.end - us / scaleUs, end: down.end, us };
}

/**
 * Where the slack runs out: `slackUs` after the wait begins, clamped to the
 * downlink arc. `passed` is the engine's own test for a late frame's cause,
 * a wait longer than the slack.
 */
export function slackTick(
  state: LedgerState,
  slackUs: number,
  scaleUs: number,
): { at: number; passed: boolean } | null {
  const down = ringArcs(state, scaleUs).find((a) => a.stage === "downlinkUs");
  if (!down) return null;
  const waitStart = down.end - Math.min(state.queueDelayUs, down.us) / scaleUs;
  const at = Math.min(Math.max(waitStart + slackUs / scaleUs, down.start), down.end);
  return { at, passed: state.queueDelayUs > slackUs };
}

/**
 * The same click on a local gaming PC, as far along as the stream's click is:
 * a local stage is counted once the stream has spent the same stage. Fed from
 * `arithmetic.localLedgerUs` (the engine's `local_ledger()`), so it closes at
 * `localRoundTripUs`.
 */
export function localState(state: LedgerState, localLedgerUs: Record<string, number>): LedgerState {
  const out: LedgerState = {
    inputUs: 0,
    uplinkUs: 0,
    renderUs: 0,
    encodeUs: 0,
    downlinkUs: 0,
    decodeUs: 0,
    displayUs: 0,
    roundTripUs: 0,
    networkUs: 0,
    queueDelayUs: 0,
    framesSent: 0,
    framesPastDeadline: 0,
  };
  for (const [stage] of STAGES) {
    const us = state[stage] > 0 ? (localLedgerUs[stageName(stage)] ?? 0) : 0;
    out[stage] = us;
    out.roundTripUs += us;
  }
  out.networkUs = out.uplinkUs + out.downlinkUs;
  return out;
}

/** The late frames at the display: bars up to the cap, and the sentence. */
export function lateTally(
  state: LedgerState,
  cap: number = TALLY_BARS,
): { bars: number; more: number; late: number; sent: number; text: string } | null {
  if (state.framesSent <= 0) return null;
  const late = state.framesPastDeadline;
  return {
    bars: Math.min(late, cap),
    more: Math.max(0, late - cap),
    late,
    sent: state.framesSent,
    text: `${late} late of ${state.framesSent} sent`,
  };
}

/** The ring's caption. Keeps the twin's "illustrative" wording for the split. */
export function ringCaption(state: LedgerState, scaleUs: number): string {
  const lap = `${ms(scaleUs)} ms`;
  if (scaleUs <= 0) return "";
  if (state.roundTripUs <= 0) {
    return `One lap of the ring is ${lap}, the closed round trip · stage split illustrative`;
  }
  const laps = state.roundTripUs / scaleUs;
  const share =
    state.roundTripUs === scaleUs
      ? `one full lap of ${lap}`
      : laps < 1
        ? `${Math.round(laps * 100)}% of a ${lap} lap`
        : `${laps.toFixed(2)} laps of ${lap}`;
  return `${ms(state.roundTripUs)} ms round trip, network ${ms(state.networkUs)} ms · ${share} · stage split illustrative`;
}

/**
 * The line under the caption while frames wait: what the hatch and the tick
 * are, in the step's own numbers. "" when nothing is waiting.
 */
export function queueCaption(state: LedgerState, slackUs: number): string {
  const q = state.queueDelayUs;
  if (q <= 0 || state.downlinkUs <= 0) return "";
  const wait = q < 10 ? (q / 1000).toFixed(3) : ms(q);
  const verdict = q > slackUs ? `passed by ${ms(q - slackUs)} ms` : "not passed";
  return `Hatched: ${wait} ms waiting in the queue · tick: the ${ms(slackUs)} ms slack, ${verdict}`;
}

/** The text at the start notch: what a lap is, and what was not drawn. */
export function notchLabel(state: LedgerState, scaleUs: number): string {
  const over = overrunUs(state, scaleUs);
  const lap = `one lap = ${ms(scaleUs)} ms`;
  return over > 0 ? `${lap} · +${ms(over)} ms past ${MAX_LAPS} laps, not drawn` : lap;
}

/** Where an arc's time label goes: the middle of its drawn part. */
export function labelAt(arc: Span): number | null {
  const d = drawn(arc);
  return d ? (d.start + d.end) / 2 : null;
}

/** Where an arc's leader leaves it: the middle of its first stretch, which is
 * the side of the map its stage lives on even when the arc runs on for laps. */
export function leaderAt(arc: Span): number | null {
  const d = drawn(arc);
  return d ? d.start + Math.min(d.end - d.start, 0.3) / 2 : null;
}

// ---- The track ----------------------------------------------------------------

/** The first lap's rectangle and corner radius, and the gap between laps. */
export interface Track {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  r: number;
  gap: number;
}

/** A track round a set of boxes, `inset` outside them. */
export function ringTrack(
  regions: readonly { x: number; y: number; w: number; h: number }[],
  inset: number = RING_INSET,
  r: number = RING_RADIUS,
  gap: number = LAP_GAP,
): Track {
  const x0 = Math.min(...regions.map((b) => b.x)) - inset;
  const y0 = Math.min(...regions.map((b) => b.y)) - inset;
  const x1 = Math.max(...regions.map((b) => b.x + b.w)) + inset;
  const y1 = Math.max(...regions.map((b) => b.y + b.h)) + inset;
  return { x0, y0, x1, y1, r, gap };
}

export interface TrackPoint {
  x: number;
  y: number;
  /** Unit normal pointing away from the map. */
  nx: number;
  ny: number;
}

// A lap is eight pieces: bottom, bottom-right corner, right, top-right corner,
// top, top-left corner, left, bottom-left corner. It starts at the bottom-left
// beside the controls and runs along the bottom (the uplink's side), up the
// right edge (the rig), back along the top (encoder, downlink, app) and down
// the left edge to where it began. Each piece takes the same share of every
// lap (the first lap's lengths), so the same fraction of a lap is the same
// place round the map on every lap, and a notch lines up across laps.
function shares(t: Track): number[] {
  const lh = t.x1 - t.x0 - 2 * t.r;
  const lv = t.y1 - t.y0 - 2 * t.r;
  const c = (Math.PI * t.r) / 2;
  const lens = [lh, c, lv, c, lh, c, lv, c];
  const total = lens.reduce((a, b) => a + b, 0);
  let acc = 0;
  return lens.map((l) => (acc += l / total));
}

/** Fractions of a lap at which the track turns: piece ends, corners in fifths. */
function breaks(t: Track): number[] {
  const ends = shares(t);
  const out: number[] = [];
  let prev = 0;
  ends.forEach((end, i) => {
    if (i % 2 === 1) for (let k = 1; k < 5; k++) out.push(prev + ((end - prev) * k) / 5);
    out.push(end);
    prev = end;
  });
  return out;
}

function pointOnLap(lap: number, f: number, t: Track): TrackPoint {
  const g = lap * t.gap;
  const X0 = t.x0 - g;
  const Y0 = t.y0 - g;
  const X1 = t.x1 + g;
  const Y1 = t.y1 + g;
  const R = t.r + g;
  const ends = shares(t);
  const frac = Math.min(Math.max(f, 0), 1);
  let i = ends.findIndex((e) => frac <= e);
  if (i < 0) i = 7;
  const from = i === 0 ? 0 : ends[i - 1];
  const u = ends[i] > from ? (frac - from) / (ends[i] - from) : 0;
  const corner = (cx: number, cy: number, a0: number): TrackPoint => {
    const a = a0 - (u * Math.PI) / 2;
    return { x: cx + R * Math.cos(a), y: cy + R * Math.sin(a), nx: Math.cos(a), ny: Math.sin(a) };
  };
  switch (i) {
    case 0:
      return { x: X0 + R + u * (X1 - X0 - 2 * R), y: Y1, nx: 0, ny: 1 };
    case 1:
      return corner(X1 - R, Y1 - R, Math.PI / 2);
    case 2:
      return { x: X1, y: Y1 - R - u * (Y1 - Y0 - 2 * R), nx: 1, ny: 0 };
    case 3:
      return corner(X1 - R, Y0 + R, 0);
    case 4:
      return { x: X1 - R - u * (X1 - X0 - 2 * R), y: Y0, nx: 0, ny: -1 };
    case 5:
      return corner(X0 + R, Y0 + R, -Math.PI / 2);
    case 6:
      return { x: X0, y: Y0 + R + u * (Y1 - Y0 - 2 * R), nx: -1, ny: 0 };
    default:
      return corner(X0 + R, Y1 - R, -Math.PI);
  }
}

/**
 * The point `laps` along the track. A whole number of laps is the end of that
 * lap (where the ring closes, at the start notch), not the start of the next.
 */
export function pointAt(laps: number, track: Track): TrackPoint {
  const l = Math.max(laps, 0);
  const lap = l > 0 && Number.isInteger(l) ? l - 1 : Math.floor(l);
  return pointOnLap(lap, l - lap, track);
}

/** The points of the track from `start` to `end` laps, as a polyline. */
export function arcPoints(start: number, end: number, track: Track): TrackPoint[] {
  const pts: TrackPoint[] = [];
  if (end <= start) return pts;
  const turns = breaks(track);
  const first = Math.floor(start);
  const last = Number.isInteger(end) ? end - 1 : Math.floor(end);
  for (let lap = first; lap <= last; lap++) {
    const a = Math.max(start, lap) - lap;
    const b = Math.min(end, lap + 1) - lap;
    if (b <= a) continue;
    pts.push(pointOnLap(lap, a, track));
    for (const f of turns) if (f > a + 1e-9 && f < b - 1e-9) pts.push(pointOnLap(lap, f, track));
    pts.push(pointOnLap(lap, b, track));
  }
  return pts;
}

const n3 = (v: number) => String(Math.round(v * 1000) / 1000);

/** An SVG path along the track from `start` to `end` laps ("" when empty). */
export function arcPath(start: number, end: number, track: Track): string {
  return arcPoints(start, end, track)
    .map((p, i) => `${i === 0 ? "M" : "L"} ${n3(p.x)} ${n3(p.y)}`)
    .join(" ");
}

/** The drawn length of a polyline, for tests that compare arcs by eye's measure. */
export function pathLength(pts: readonly { x: number; y: number }[]): number {
  let d = 0;
  for (let i = 1; i < pts.length; i++) d += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
  return d;
}

/** The nearest point of a box to a point: where a leader meets its region. */
export function nearestOnBox(
  p: { x: number; y: number },
  b: { x: number; y: number; w: number; h: number },
): { x: number; y: number } {
  return {
    x: Math.min(Math.max(p.x, b.x), b.x + b.w),
    y: Math.min(Math.max(p.y, b.y), b.y + b.h),
  };
}

/** WCAG relative-luminance contrast of two #rrggbb colours. */
export function contrast(a: string, b: string): number {
  const lum = (hex: string) => {
    const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
    const [r, g, bl] = c.map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
  };
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

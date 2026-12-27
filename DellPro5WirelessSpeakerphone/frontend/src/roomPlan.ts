// Geometry for the room view: pure functions, no React. The room is drawn
// in plan at one fixed scale for every room, so a small room looks small.
// The acoustics here are the two lines the page needs to follow a moved
// puck; they mirror backend/app/room.py and test/roomPlan.test.ts holds
// them to the backend's own figures.

export const PX_PER_M = 90;
export const PLAN_PAD = 22;
export const DECAY_MAX_MS = 800;
export const DECAY_FLOOR_DB = -60;
// Room a seat label needs beside it, in metres (about 110 px).
export const LABEL_M = 1.3;
export const LABEL_PX = 110;

export interface PlanRoom {
  lengthM: number;
  widthM: number;
  t60S: number;
  criticalDistanceM: number;
}

export interface PlanSeat {
  id: string;
  label: string;
  x: number;
  y: number;
}

export interface SeatOnPlan extends PlanSeat {
  distanceM: number;
  drrDb: number;
  inPickupRange: boolean;
  insideCriticalDistance: boolean;
  // Pixel position, and where its label goes (pointing away from the puck).
  px: number;
  py: number;
  labelX: number;
  labelY: number;
  anchor: "start" | "end";
}

export function toPx(m: number): number {
  return PLAN_PAD + m * PX_PER_M;
}

export function planSize(room: PlanRoom): { width: number; height: number } {
  return {
    width: room.lengthM * PX_PER_M + 2 * PLAN_PAD,
    height: room.widthM * PX_PER_M + 2 * PLAN_PAD,
  };
}

export function distanceM(puck: { x: number; y: number }, seat: { x: number; y: number }): number {
  return Math.hypot(seat.x - puck.x, seat.y - puck.y);
}

// Direct-to-reverberant ratio at r metres: 0 dB at the critical distance,
// 6 dB down for each doubling.
export function drrDb(r: number, criticalDistanceM: number): number {
  return -20 * Math.log10(r / criticalDistanceM);
}

export function seatsOnPlan(
  room: PlanRoom,
  puck: { x: number; y: number },
  seats: PlanSeat[],
  pickupRangeM: number,
): SeatOnPlan[] {
  return seats.map((s) => {
    const d = distanceM(puck, s);
    // The label goes on the side away from the nearest other seat, so two
    // neighbours' labels part; a wall closer than the label is long wins.
    const others = seats.filter((o) => o.id !== s.id);
    const nearest = others.reduce<PlanSeat | null>(
      (best, o) => (best === null || distanceM(s, o) < distanceM(s, best) ? o : best),
      null,
    );
    let anchor: "start" | "end" = nearest !== null && nearest.x > s.x ? "end" : "start";
    if (anchor === "start" && room.lengthM - s.x < LABEL_M) anchor = "end";
    if (anchor === "end" && s.x < LABEL_M) anchor = "start";
    // Below the seat when it sits below the puck, unless the wall is there.
    const below = s.y >= puck.y && room.widthM - s.y > 0.4;
    return {
      ...s,
      distanceM: d,
      drrDb: drrDb(d, room.criticalDistanceM),
      inPickupRange: d <= pickupRangeM + 1e-9,
      insideCriticalDistance: d < room.criticalDistanceM,
      px: toPx(s.x),
      py: toPx(s.y),
      labelX: toPx(s.x) + (anchor === "start" ? 12 : -12),
      labelY: toPx(s.y) + (below ? 18 : -10),
      anchor,
    };
  });
}

export function countInside(seats: SeatOnPlan[]): { inRange: number; insideCritical: number } {
  return {
    inRange: seats.filter((s) => s.inPickupRange).length,
    insideCritical: seats.filter((s) => s.insideCriticalDistance).length,
  };
}

// The room's echo t milliseconds after a sound stops: 60 dB per T60.
export function decayDb(t60S: number, tMs: number): number {
  return (-60 * tMs) / (t60S * 1000);
}

// The echo outside a canceller filter of tailMs: the decay at the tail.
export function residualDb(t60S: number, tailMs: number): number {
  return decayDb(t60S, tailMs);
}

// The decay line inside a w x h strip, clipped at the strip's floor.
export function decayLine(t60S: number, w: number, h: number): { x1: number; y1: number; x2: number; y2: number } {
  const tFloor = Math.min(DECAY_MAX_MS, t60S * 1000 * (DECAY_FLOOR_DB / -60));
  const db = decayDb(t60S, tFloor);
  return { x1: 0, y1: 0, x2: (tFloor / DECAY_MAX_MS) * w, y2: (db / DECAY_FLOOR_DB) * h };
}

export function msToX(ms: number, w: number): number {
  return (Math.min(ms, DECAY_MAX_MS) / DECAY_MAX_MS) * w;
}

export function dbToY(db: number, h: number): number {
  return (Math.max(db, DECAY_FLOOR_DB) / DECAY_FLOOR_DB) * h;
}

export function fmtDb(db: number): string {
  const v = Math.abs(db) < 0.05 ? 0 : db;
  return `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(1)} dB`;
}

// One sentence for a screen reader: the plan cannot be seen, so say it.
export function describePlan(
  roomName: string,
  room: PlanRoom,
  seats: SeatOnPlan[],
  pickupRangeM: number,
): string {
  const c = countInside(seats);
  const list = seats
    .map((s) => `${s.label} at ${s.distanceM.toFixed(1)} metres, ${fmtDb(s.drrDb)} direct to reverberant`)
    .join("; ");
  return (
    `${roomName}, drawn from above. Dell's pickup range is ${pickupRangeM} metres: ` +
    `${c.inRange} of ${seats.length} seats are inside it. The room's critical distance is ` +
    `${room.criticalDistanceM.toFixed(2)} metres by the twin's estimate: ${c.insideCritical} of ` +
    `${seats.length} seats are inside it. Seats: ${list}.`
  );
}

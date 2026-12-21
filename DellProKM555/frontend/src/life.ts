// Pure helpers for the desk page: the two battery lives recomputed for the
// sliders, where a cell's level is drawn, how two boxes are joined, and how
// milliamp-hours and months are written. No React and no DOM, so
// `node --test` can run them (test/life.test.ts).
//
// The arithmetic is backend/app/load.py's, written a second time. It reads
// every constant from the `figures` block the backend serves, and
// backend/tests/test_frontend_fixture.py saves a table of the backend's own
// answers that test/life.test.ts holds this file to.

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// The fields of the served figures block that the arithmetic needs.
export interface LifeFigures {
  claimMonths: number;
  daysPerMonth: number;
  kbCapacityMah: number;
  mouseCapacityMah: number;
  mouseCellV: number;
  kbAwakeUa: number;
  sleepUa: number;
  qKeyUc: number;
  mouseMoveUa: number;
  mouseIdleUa: number;
  railV: number;
  boostEta: number;
}

// One desk: hours awake on an active day, keystrokes on it, hours the mouse
// spends moving on it, and active days in a week. The other days are asleep.
export interface Desk {
  awakeH: number;
  keystrokes: number;
  moveH: number;
  activeDays: number;
}

const UC_PER_MAH = 3.6e6;

// A week of the keyboard, mAh at its cells, by what drew it.
export function keyboardWeek(f: LifeFigures, d: Desk) {
  const awake = (d.activeDays * d.awakeH * f.kbAwakeUa) / 1000;
  const asleep =
    ((d.activeDays * (24 - d.awakeH) + (7 - d.activeDays) * 24) * f.sleepUa) / 1000;
  const keystrokes = (d.activeDays * d.keystrokes * f.qKeyUc) / UC_PER_MAH;
  return { awake, asleep, keystrokes, total: awake + asleep + keystrokes };
}

// Milliamp-hours the mouse's cell gives up for each one its rail delivers.
export function boostFactor(f: LifeFigures): number {
  return f.railV / (f.mouseCellV * f.boostEta);
}

// A week of the mouse, mAh at its cell. Movement cannot exceed hours awake.
export function mouseWeek(f: LifeFigures, d: Desk) {
  const moveH = Math.min(d.moveH, d.awakeH);
  const ideal = f.railV / f.mouseCellV;
  const moving = (ideal * d.activeDays * moveH * f.mouseMoveUa) / 1000;
  const idle = (ideal * d.activeDays * (d.awakeH - moveH) * f.mouseIdleUa) / 1000;
  const asleep =
    (ideal * (d.activeDays * (24 - d.awakeH) + (7 - d.activeDays) * 24) * f.sleepUa) / 1000;
  const boostLoss = (moving + idle + asleep) * (1 / f.boostEta - 1);
  return { moving, idle, asleep, boostLoss, total: moving + idle + asleep + boostLoss };
}

export function months(capacityMah: number, weekMah: number, daysPerMonth: number): number {
  return weekMah > 0 ? capacityMah / (weekMah / 7) / daysPerMonth : Infinity;
}

export interface DeskLife {
  kbMonths: number;
  mouseMonths: number;
  // Share of the keyboard's weekly charge that keystrokes take.
  keystrokeShare: number;
  // Share of the mouse's weekly charge that movement takes, converter loss included.
  movementShare: number;
  kbMeetsClaim: boolean;
  mouseMeetsClaim: boolean;
  first: "keyboard" | "mouse" | "together";
}

export function deskLife(f: LifeFigures, d: Desk): DeskLife {
  const kb = keyboardWeek(f, d);
  const mouse = mouseWeek(f, d);
  const kbMonths = months(f.kbCapacityMah, kb.total, f.daysPerMonth);
  const mouseMonths = months(f.mouseCapacityMah, mouse.total, f.daysPerMonth);
  return {
    kbMonths,
    mouseMonths,
    keystrokeShare: kb.total > 0 ? kb.keystrokes / kb.total : 0,
    movementShare: mouse.total > 0 ? mouse.moving / f.boostEta / mouse.total : 0,
    kbMeetsClaim: kbMonths >= f.claimMonths,
    mouseMeetsClaim: mouseMonths >= f.claimMonths,
    first:
      Math.abs(kbMonths - mouseMonths) < 0.05
        ? "together"
        : kbMonths < mouseMonths
          ? "keyboard"
          : "mouse",
  };
}

// The filled part of a cell drawn `pct` percent full, rising from the bottom.
export function levelBox(pct: number, cell: Box, inset = 0.5): Box {
  const share = Math.max(0, Math.min(1, pct / 100));
  const h = (cell.h - 2 * inset) * share;
  return { x: cell.x + inset, y: cell.y + cell.h - inset - h, w: cell.w - 2 * inset, h };
}

// Join two boxes with one straight line, drawn from `a` to `b`. Side by side:
// edge to edge at a height both boxes share where they can. Stacked: from the
// facing edge of one to the facing edge of the other.
export function joinBoxes(a: Box, b: Box): { x1: number; y1: number; x2: number; y2: number } {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const apart = a.x + a.w <= b.x || b.x + b.w <= a.x;
  if (apart) {
    const aLeft = a.x <= b.x;
    const ya = clamp(b.y + b.h / 2, a.y + 0.8, a.y + a.h - 0.8);
    const yb = clamp(a.y + a.h / 2, b.y + 0.8, b.y + b.h - 0.8);
    return aLeft
      ? { x1: a.x + a.w, y1: ya, x2: b.x, y2: yb }
      : { x1: a.x, y1: ya, x2: b.x + b.w, y2: yb };
  }
  const lo = Math.max(a.x, b.x);
  const hi = Math.min(a.x + a.w, b.x + b.w);
  const x = (lo + hi) / 2;
  return a.y <= b.y
    ? { x1: x, y1: a.y + a.h, x2: x, y2: b.y }
    : { x1: x, y1: a.y, x2: x, y2: b.y + b.h };
}

// Milliamp-hours: three decimals under 1, two under 100, whole above, never "-0".
export function formatMah(mah: number): string {
  const v = Math.abs(mah) < 0.0005 ? 0 : mah;
  if (v === 0) return "0 mAh";
  if (v < 1) return `${v.toFixed(3)} mAh`;
  if (v < 100) return `${v.toFixed(2)} mAh`;
  return `${Math.round(v).toLocaleString("en-US")} mAh`;
}

// Months of life: "37.2 months"; past ten years the model is not worth a decimal.
export function formatMonths(m: number): string {
  if (!Number.isFinite(m)) return "no draw";
  if (m >= 120) return "over 10 years";
  return `${m.toFixed(1)} months`;
}

// A share or a level. Near full the page needs the decimals: a first day
// takes a tenth of a percent.
export function formatPct(pct: number): string {
  if (pct <= 0) return "0%";
  if (pct >= 100) return "100%";
  if (pct > 99.99) return "over 99.99%";
  if (pct >= 99) return `${pct.toFixed(2)}%`;
  return pct < 10 ? `${pct.toFixed(1)}%` : `${Math.round(pct)}%`;
}

export function formatUa(ua: number): string {
  return `${ua < 100 ? ua.toFixed(1) : Math.round(ua)} µA`;
}

// The trace's own clock: "day 0", "8 hours", "day 7", "month 12", "month 34.8".
export function formatWhen(day: number, daysPerMonth: number): string {
  if (day < 0.0005) return "day 0";
  if (day < 1 - 1e-9) {
    const h = day * 24;
    return h < 1 ? `${Math.round(h * 60)} min` : `${Math.round(h)} hours`;
  }
  if (day < 28) return `day ${Math.round(day)}`;
  const m = day / daysPerMonth;
  return `month ${Math.abs(m - Math.round(m)) < 0.01 ? Math.round(m) : m.toFixed(1)}`;
}

// Slider minutes as "30 minutes", "1 hour", "1 h 30 min".
export function formatMinutes(minutes: number): string {
  if (minutes < 60) return `${Math.round(minutes)} minutes`;
  const h = Math.floor(minutes / 60);
  const rest = Math.round(minutes - 60 * h);
  if (rest === 0) return h === 1 ? "1 hour" : `${h} hours`;
  return `${h} h ${rest} min`;
}

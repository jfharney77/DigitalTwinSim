// Pure wording for the coverage read-out (GET /api/coverage). The numbers are
// the backend's; nothing here computes a watt.
import type { Coverage, CoverageRow, ProfileCoverage } from "./types";

function watts(v: number): string {
  return `${Math.round(v * 10) / 10} W`;
}

// Hours from a full pack to the hybrid floor, as a reader would say them.
export function hoursText(hours: number): string {
  if (hours >= 24) return "more than a day";
  if (hours >= 10) return `about ${Math.round(hours)} h`;
  return `about ${hours.toFixed(1)} h`;
}

// One workload on one adapter: covered with room, or short by so much.
export function coverCell(c: Coverage, floorPct: number): string {
  if (c.shortfallW <= 0) {
    return c.headroomW > 0 ? `covered, ${watts(c.headroomW)} spare` : "covered, nothing spare";
  }
  const lasts = c.hoursToFloor == null ? "" : `, ${hoursText(c.hoursToFloor)} to ${floorPct}%`;
  return `${watts(c.shortfallW)} from the battery${lasts}`;
}

// "covers up to N W of graphics", and whether that is all the machine allows.
export function graphicsCell(row: CoverageRow, cov: ProfileCoverage): string {
  const all = row.graphicsCoveredW >= cov.gpuCeilingW;
  return `${watts(row.graphicsCoveredW)}${all ? " (all it may draw)" : ""}`;
}

export function chargeCell(row: CoverageRow): string {
  if (row.game.shortfallW > 0) return "none: the battery is helping";
  return row.chargeWGame > 0 ? watts(row.chargeWGame) : "none";
}

// A sweep cell: an assumed graphics power against one adapter.
export function sweepCell(shortfallW: number, hoursToFloor: number | null): string {
  if (shortfallW <= 0) return "covered";
  return `${watts(shortfallW)} short${hoursToFloor == null ? "" : `, ${hoursText(hoursToFloor)}`}`;
}

// The sentence under the heading: the sum the table rests on.
export function coverageLead(cov: ProfileCoverage): string {
  const cap =
    cov.combinedCapW == null
      ? ""
      : ` Dell allows the processor and graphics ${watts(cov.combinedCapW)} together,` +
        ` so beside that processor the graphics may draw ${watts(cov.gpuCeilingW)}.`;
  return (
    `Each adapter's watts, less about ${watts(cov.restW)} for the rest of the machine` +
    ` (the twin's estimate) and ${watts(cov.cpuBaseW)} for the processor.` +
    cap
  );
}

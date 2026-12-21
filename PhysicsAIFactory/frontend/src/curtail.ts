// DCI-295: wording and event edits for the curtailment table. Pure, so it is
// tested under node (test/curtail.test.ts) against test/fixtures/curtail.json,
// which backend/tests/test_curtail.py keeps current.
import type { CurtailMethod, CurtailReport, CurtailRow, SimEvent } from "./types";

export const METHOD_LABEL: Record<CurtailMethod, string> = {
  clock: "Slow every GPU's clock",
  shrink: "Idle part of the job's GPUs",
  stop: "Stop the job",
};

const pct = (f: number, digits = 0) => `${(100 * f).toFixed(digits)}%`;

// What the method did to meet the request, in one cell.
export function how(row: CurtailRow): string {
  if (row.method === "clock") {
    return row.clockFloorHit
      ? `clock at its floor, ${row.minClockFraction.toFixed(2)}, and work held back`
      : `clock ${row.minClockFraction.toFixed(3)} of full`;
  }
  const parked = `${row.maxGpusIdled} GPUs idle (${pct(row.idledFraction, 1)})`;
  const restarts = `${row.restarts} restart${row.restarts === 1 ? "" : "s"}`;
  const rewind = row.rewindB > 0 ? `, ${row.rewindB.toFixed(2)} B rewound` : "";
  return `${parked}, ${restarts}${rewind}`;
}

export function metLine(report: CurtailReport): string {
  const played = report.rows.find((r) => r.played) ?? report.rows[0];
  const ask = `${pct(report.requestedFraction)} for ${report.hours} h`;
  return played.met
    ? `Grid request met: yes (${ask}, held at ${played.peakDeliveredMw.toFixed(3)} MW of ${played.targetMw.toFixed(3)} MW)`
    : `Grid request met: no (${ask}: ${played.peakDeliveredMw.toFixed(3)} MW drawn, ${played.targetMw.toFixed(3)} MW allowed)`;
}

// "6.1 times the clock's loss", against the cheapest row that met the request.
export function againstCheapest(report: CurtailReport, row: CurtailRow): string {
  const best = report.rows.find((r) => r.method === report.cheapest);
  if (!best || best.method === row.method || best.lostFactoryHours <= 0) return "";
  return `${(row.lostFactoryHours / best.lostFactoryHours).toFixed(1)} × ${best.method}`;
}

export function closedForm(report: CurtailReport): string {
  const floor =
    `The clock alone carries a cut of up to ${pct(report.clockFloorCut, 1)} of GPU power, ` +
    `at ${pct(1 - report.clockFloorSpeed, 1)} fewer tokens.`;
  if (report.clockForRequest == null || report.speedForRequest == null) {
    return (
      `Per GPU at full load, cutting power by ${pct(report.requestedFraction)} is past what the clock can do. ` +
      floor
    );
  }
  return (
    `Per GPU at full load, cutting power by ${pct(report.requestedFraction)} needs clock ` +
    `${report.clockForRequest.toFixed(3)} and costs ${pct(1 - report.speedForRequest, 1)} of the tokens, ` +
    `or ${pct(report.idledForRequest, 1)} of the GPUs idle. ` +
    floor
  );
}

export function withMethod(events: SimEvent[], method: CurtailMethod): SimEvent[] {
  return events.map((e) => (e.action === "curtail" ? { ...e, method } : e));
}

export function withNotice(events: SimEvent[], noticeMin: number): SimEvent[] {
  return events.map((e) => (e.action === "curtail" ? { ...e, noticeMin } : e));
}

export function withFraction(events: SimEvent[], value: number): SimEvent[] {
  return events.map((e) => (e.action === "curtail" ? { ...e, value } : e));
}

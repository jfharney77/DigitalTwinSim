// DCI-158: the words of the optics thermal panel. Pure, so it can be tested
// under node (test/thermalChart.test.ts). Every number is the backend's
// (backend/app/thermal.py); nothing here solves for a fan speed.
import type { ThermalResponse, ThermalRow } from "./types.ts";

export function rowAt(data: ThermalResponse, tIn: number): ThermalRow | undefined {
  return data.rows.find((r) => r.tIn === tIn);
}

export function fanText(w: number | null, ceiling: number): string {
  return w === null ? `no fan speed is enough above ${ceiling} °C` : `${w} W of fans`;
}

export function speedText(s: number | null): string {
  return s === null ? "—" : `${Math.round(s * 100)}% speed`;
}

export function headline(data: ThermalResponse, row: ThermalRow): string {
  const t = row.tIn;
  if (row.intakeFanW === null) {
    return `At ${t} °C inlet neither direction can keep the optics at their case limit.`;
  }
  if (row.exhaustFanW === null) {
    return (
      `At ${t} °C inlet only the ports-to-the-cold-aisle direction works: ` +
      `${row.intakeFanW} W of fans. Facing the hot aisle the switch stops at ` +
      `${data.exhaustCeilingC} °C.`
    );
  }
  return (
    `At ${t} °C inlet the fans need ${row.intakeFanW} W with the ports facing the ` +
    `cold aisle and ${row.exhaustFanW} W facing the hot one, where the optics breathe ` +
    `air ${row.exhaustPreheatK} K warmer.`
  );
}

export function liquidText(data: ThermalResponse, row: ThermalRow): string {
  const best = row.intakeFanW;
  return (
    `Fans only: the liquid-cooled Z9964FL-ON has no fan wall. Dell's maximum ` +
    `figures differ by ${data.flGapW} W, the worst case; here it saves ` +
    (best === null ? "the whole fan wall" : `${best} W`) +
    `, and what its coolant side costs is not modelled.`
  );
}

export function fleetText(data: ThermalResponse): string {
  return (
    `At ${data.typicalInletC} °C, a ${data.fleetEndpoints.toLocaleString("en-US")}-endpoint ` +
    `fabric's ${data.fleetSwitches} switches facing the hot aisle use about ` +
    `${data.fleetOrientationMwhYear.toLocaleString("en-US")} MWh a year more on fans.`
  );
}

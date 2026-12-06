import type { AirFieldResponse } from "./types";

// The illustrative air field for one tick. The backend sends one shape per
// heat source and, per tick, how many kelvin each source adds to fully
// mixed air; a cell is the inlet plus the weighted sum. The model and its
// tests live in backend/app/airfield.py. This file only adds them up.
export interface AirGrid {
  cols: number;
  rows: number;
  cells: Float32Array; // row-major, °C
  hottest: { row: number; col: number; tempC: number; fan: number };
}

export function airGrid(air: AirFieldResponse | null, tick: number): AirGrid | null {
  const frame = air?.frames[tick];
  if (!air || !frame) return null;
  const kernel = air.kernels[frame.kernel];
  if (!kernel) return null;
  const n = air.rows * air.cols;
  const cells = new Float32Array(n).fill(frame.inletC);
  frame.riseK.forEach((k, s) => {
    if (!k) return;
    const shape = kernel.shapes[s];
    for (let i = 0; i < n; i++) cells[i] += k * shape[i];
  });
  let best = 0;
  for (let i = 1; i < n; i++) if (cells[i] > cells[best]) best = i;
  const row = Math.floor(best / air.cols);
  return {
    cols: air.cols,
    rows: air.rows,
    cells,
    hottest: { row, col: best % air.cols, tempC: cells[best], fan: air.rowFan[row] },
  };
}

export function hottestText(g: AirGrid): string {
  const back = Math.round((100 * (g.hottest.col + 0.5)) / g.cols);
  return `Hottest air ${g.hottest.tempC.toFixed(1)} °C, behind fan ${g.hottest.fan + 1}, ${back}% of the way from front to rear`;
}

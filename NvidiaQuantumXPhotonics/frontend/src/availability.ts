// DCI-130: expected port-hours lost per switch per year, both builds.
//
// The same closed forms as backend/app/availability.py, so the panel can
// answer while a slider moves. The part counts are never typed here: they
// arrive in `counts` from GET /api/resiliency, which reads them from the
// engine. backend/tests/test_frontend_fixture.py keeps the two equal on a
// set of saved cases (test/fixtures/availability.json).
//
// Every rate is an estimate; every result is conditional on them.

export interface Counts {
  ports: number;
  modules: number;
  lasersPerModule: number;
  portsPerModule: number;
  lasers: number;
  elsModules: number;
  portsPerLaser: number;
  portsPerEls: number;
  engines: number;
  portsPerOsa: number;
}

// Failure rates in FIT (failures per 10^9 hours), times in hours. The keys
// are the ids GET /api/resiliency serves its rates under.
export interface Rates {
  laser_fit: number;
  els_fit: number;
  module_fit: number;
  engine_fit: number;
  wait_hours: number;
  swap_hours: number;
  osa_dark_hours: number;
  switch_out_hours: number;
}

export interface Units {
  hoursPerYear: number;
  fitHours: number;
}

export interface Result {
  pluggableLasers: number;
  pluggableElectronics: number;
  cpoLasers: number;
  cpoEls: number;
  cpoEngines: number;
  pluggable: number;
  cpoFaceplate: number;
  cpo: number;
  ratio: number;
  ceilingRatio: number;
  portHoursPerEngineFit: number;
  engineFitForParity: number | null;
  engineFitForTenX: number | null;
  incidentRatio: number;
}

const perYear = (fit: number, u: Units) => (fit / u.fitHours) * u.hoursPerYear;

export function terms(c: Counts, r: Rates, u: Units) {
  const faceplate = r.wait_hours + r.swap_hours;
  const moduleOutage = c.portsPerModule * faceplate;
  return {
    pluggableLasers: c.modules * c.lasersPerModule * perYear(r.laser_fit, u) * moduleOutage,
    pluggableElectronics: c.modules * perYear(r.module_fit, u) * moduleOutage,
    cpoLasers:
      c.lasers *
      perYear(r.laser_fit, u) *
      (c.portsPerLaser * r.wait_hours + c.portsPerEls * r.swap_hours),
    cpoEls: c.elsModules * perYear(r.els_fit, u) * c.portsPerEls * faceplate,
    cpoEngines:
      c.engines *
      perYear(r.engine_fit, u) *
      (c.portsPerOsa * r.osa_dark_hours + c.ports * r.switch_out_hours),
  };
}

// Pluggable port-hours lost over co-packaged, at a given engine rate.
export function ratioAt(c: Counts, r: Rates, u: Units, engineFit: number): number {
  const t = terms(c, { ...r, engine_fit: engineFit }, u);
  return (t.pluggableLasers + t.pluggableElectronics) / (t.cpoLasers + t.cpoEls + t.cpoEngines);
}

// The engine rate at which the ratio equals `target`; null when not even an
// engine that never fails reaches it.
export function engineFitFor(c: Counts, r: Rates, u: Units, target: number): number | null {
  const t = terms(c, { ...r, engine_fit: 1 }, u);
  const room = (t.pluggableLasers + t.pluggableElectronics) / target - (t.cpoLasers + t.cpoEls);
  if (room < 0 || t.cpoEngines <= 0) return null;
  return room / t.cpoEngines;
}

export function incidentRatio(c: Counts, r: Rates): number {
  const pluggable = c.modules * (c.lasersPerModule * r.laser_fit + r.module_fit);
  const cpo = c.lasers * r.laser_fit + c.elsModules * r.els_fit + c.engines * r.engine_fit;
  return pluggable / cpo;
}

export function evaluate(c: Counts, r: Rates, u: Units): Result {
  const t = terms(c, r, u);
  const pluggable = t.pluggableLasers + t.pluggableElectronics;
  const cpoFaceplate = t.cpoLasers + t.cpoEls;
  const cpo = cpoFaceplate + t.cpoEngines;
  return {
    ...t,
    pluggable,
    cpoFaceplate,
    cpo,
    ratio: pluggable / cpo,
    ceilingRatio: pluggable / cpoFaceplate,
    portHoursPerEngineFit: terms(c, { ...r, engine_fit: 1 }, u).cpoEngines,
    engineFitForParity: engineFitFor(c, r, u, 1),
    engineFitForTenX: engineFitFor(c, r, u, 10),
    incidentRatio: incidentRatio(c, r),
  };
}

// --- the chart: ratio against the engine rate, on a log scale -----------------

export interface ChartBox {
  x: number;
  y: number;
  w: number;
  h: number;
}

export const RATIO_MIN = 0.1;
export const RATIO_MAX = 30;

// Ratio to a y coordinate, log scale, clamped to the plotted range.
export function ratioY(box: ChartBox, ratio: number): number {
  const clamped = Math.min(RATIO_MAX, Math.max(RATIO_MIN, ratio));
  const f = Math.log(clamped / RATIO_MIN) / Math.log(RATIO_MAX / RATIO_MIN);
  return box.y + box.h * (1 - f);
}

export function fitX(box: ChartBox, fit: number, maxFit: number): number {
  return box.x + box.w * Math.min(1, Math.max(0, fit / maxFit));
}

// The curve as SVG path points, sampled evenly along the engine-rate axis.
export function curve(
  box: ChartBox,
  c: Counts,
  r: Rates,
  u: Units,
  maxFit: number,
  samples = 80,
): string {
  const pts: string[] = [];
  for (let i = 0; i <= samples; i++) {
    const fit = (maxFit * i) / samples;
    const x = fitX(box, fit, maxFit);
    const y = ratioY(box, ratioAt(c, r, u, fit));
    pts.push(`${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`);
  }
  return pts.join(" ");
}

// One sentence for the readout, the same words whatever the numbers.
export function verdictLine(res: Result): string {
  const r = res.ratio;
  const how =
    r >= 10
      ? "Ten times holds at these rates"
      : r > 1
        ? `Co-packaged loses ${r.toFixed(1)} times less, short of ten`
        : r === 1
          ? "The two builds are level"
          : `Co-packaged loses ${(1 / r).toFixed(1)} times more than pluggable`;
  const ten =
    res.engineFitForTenX === null
      ? "no engine rate reaches ten times"
      : `ten times needs engines at or under ${res.engineFitForTenX.toFixed(2)} FIT`;
  return `${how}; ${ten}.`;
}

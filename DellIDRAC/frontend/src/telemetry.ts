// DCI-284: what a telemetry reporting interval costs. The same arithmetic as
// backend/app/telemetry.py, so the two sliders move without a request and the
// hosted site needs only the snapshot. backend/tests/test_telemetry.py keeps
// test/fixtures/telemetry.json equal to the backend, and
// test/telemetry.test.ts runs this file against it.

export interface BudgetInputs {
  metrics: number;
  "bytes-per-value": number;
  "servers-per-switch": number;
  uplink: number; // Gb/s
  "parse-rate": number; // MB/s a core
  "collector-cores": number;
  "stored-bytes": number;
  retention: number; // days
  disk: number; // TB
}

export interface Limit {
  id: string;
  name: string;
  used: number;
  capacity: number;
  unit: string;
  share: number;
  breaksAtS: number;
  binds: boolean;
}

export interface Budget {
  intervalS: number;
  samplePeriodS: number;
  samplesPerReport: number;
  settable: boolean;
  perServerMbps: number;
  switchMbps: number;
  uplinkShare: number;
  samplesPerS: number;
  jsonMbPerS: number;
  jsonTbPerDay: number;
  collectorCores: number;
  storedGbPerDay: number;
  retainedGb: number;
  wireToStored: number;
  limits: Limit[];
  bindingLimit: string;
  verdictId: string;
}

const DAY_S = 86_400;

function round(x: number, places: number): number {
  const k = 10 ** places;
  return Math.round(x * k) / k;
}

export function budget(
  inputs: BudgetInputs,
  floorS: number,
  intervalS: number,
  fleet: number,
): Budget {
  const period = intervalS;
  const bytesPerS = (n: number) =>
    (n * inputs.metrics * inputs["bytes-per-value"]) / period;
  const perServer = (bytesPerS(1) * 8) / 1e6;
  const switchMbps = inputs["servers-per-switch"] * perServer;
  const jsonMb = bytesPerS(fleet) / 1e6;
  const cores = jsonMb / inputs["parse-rate"];
  const perDay =
    (fleet * inputs.metrics * inputs["stored-bytes"] * DAY_S) / period / 1e9;
  const retained = perDay * inputs.retention;

  const rows: [string, string, number, number, string][] = [
    ["idrac-minimum", "iDRAC's shortest interval", floorS, intervalS, "s"],
    ["storage", "Disk for kept samples", retained, inputs.disk * 1000, "GB"],
    ["parse", "Collector cores to parse", cores, inputs["collector-cores"], "cores"],
    ["network", "Management uplink", switchMbps, inputs.uplink * 1000, "Mb/s"],
  ];
  const limits = rows
    .map(([id, name, used, capacity, unit]) => {
      const share = used / capacity;
      const floor = id === "idrac-minimum";
      return {
        id,
        name,
        used: round(used, 4),
        capacity,
        unit,
        share: round(share, 6),
        breaksAtS: round(floor ? floorS : share * period, 4),
        binds: floor ? intervalS < floorS : share > 1,
      };
    })
    // Array.prototype.sort is stable: on a tie the order above stands.
    .sort((a, b) => b.breaksAtS - a.breaksAtS);

  const broken = limits.filter((l) => l.binds);
  const verdictId =
    broken.length > 0
      ? broken[0].id
      : limits[0].id === "idrac-minimum"
        ? "fits"
        : "fits-downstream-first";

  return {
    intervalS,
    samplePeriodS: period,
    samplesPerReport: 1,
    settable: intervalS >= floorS,
    perServerMbps: round(perServer, 4),
    switchMbps: round(switchMbps, 4),
    uplinkShare: round(switchMbps / (inputs.uplink * 1000), 6),
    samplesPerS: round((fleet * inputs.metrics) / period, 2),
    jsonMbPerS: round(jsonMb, 4),
    jsonTbPerDay: round((jsonMb * DAY_S) / 1e6, 4),
    collectorCores: round(cores, 4),
    storedGbPerDay: round(perDay, 3),
    retainedGb: round(retained, 2),
    wireToStored: round(inputs["bytes-per-value"] / inputs["stored-bytes"], 1),
    limits,
    bindingLimit: limits[0].id,
    verdictId,
  };
}

// Three significant figures, so 0.0133 and 38.4 and 8,640 all read plainly.
export function fig(x: number): string {
  if (x === 0) return "0";
  const a = Math.abs(x);
  const places = a >= 100 ? 0 : a >= 10 ? 1 : a >= 1 ? 2 : a >= 0.1 ? 3 : 4;
  return x.toLocaleString("en-US", {
    minimumFractionDigits: 0,
    maximumFractionDigits: places,
  });
}

export function percent(share: number): string {
  const p = share * 100;
  if (p >= 1000) return `${Math.round(p).toLocaleString("en-US")}%`;
  return `${fig(p)}%`;
}

// A bar is as long as its share of the limit, and full when the limit is broken.
export function barWidth(share: number): number {
  return Math.max(0.5, Math.min(100, share * 100));
}

export function seconds(s: number): string {
  return s >= 1 ? `${fig(s)} s` : `${fig(s * 1000)} ms`;
}

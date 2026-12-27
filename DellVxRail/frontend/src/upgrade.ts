// DCI-285: where a rolling upgrade's hours go. The same arithmetic as
// backend/app/upgrade.py, so the sliders move without a request and the hosted
// site needs only the snapshot. backend/tests/test_upgrade.py keeps
// test/fixtures/upgrade.json equal to the backend, and test/upgrade.test.ts
// runs this file against it.

export interface UpgradeInputs {
  "used-fraction": number; // percent
  "usable-link": number; // percent
  dirty: number; // GB/s
  reboot: number; // minutes
  rejoin: number; // seconds
  writes: number; // MB/s
  resync: number; // GB/s
  checks: number; // seconds
  "repair-timer": number; // minutes
}

export interface Stage {
  id: string;
  name: string;
  seconds: number;
  share: number;
}

export interface Turn {
  usedGb: number;
  rateGbS: number;
  rho: number;
  converges: boolean;
  movedGb: number | null;
  awayS: number;
  missedGb: number;
  insideRepairTimer: boolean;
  stages: Stage[];
  totalS: number | null;
}

export interface Cluster {
  hosts: number;
  totalS: number | null;
  startsS: number[];
  rebootShare: number | null;
  networkShare: number | null;
  restMemoryShare: number;
  restMemoryFits: boolean;
}

export interface Choice {
  hosts: number;
  ram: number; // GB fitted in a host
  link: number; // Gb/s
  dirty: number; // GB/s
  reboot: number; // minutes
}

const NAMES: [string, string][] = [
  ["evacuate", "Evacuate by vMotion"],
  ["reboot", "Update and reboot"],
  ["rejoin", "Rejoin"],
  ["resync", "vSAN resync"],
  ["checks", "Checks"],
];

function round(x: number, places: number): number {
  const k = 10 ** places;
  return Math.round(x * k) / k;
}

export function hostTurn(inputs: UpgradeInputs, c: Choice): Turn {
  const used = (c.ram * inputs["used-fraction"]) / 100;
  const rate = (c.link * inputs["usable-link"]) / 100 / 8;
  const rho = c.dirty / rate;
  const converges = rho < 1;
  const rebootS = c.reboot * 60;
  const away = rebootS + inputs.rejoin;
  const missed = (inputs.writes / 1000) * away;
  const base = {
    usedGb: round(used, 1),
    rateGbS: round(rate, 4),
    rho: round(rho, 4),
    converges,
    awayS: away,
    missedGb: round(missed, 2),
    insideRepairTimer: away < inputs["repair-timer"] * 60,
  };
  if (!converges) return { ...base, movedGb: null, stages: [], totalS: null };
  const sent = used / (1 - rho);
  const secs = [sent / rate, rebootS, inputs.rejoin, missed / inputs.resync, inputs.checks];
  const total = secs.reduce((a, b) => a + b, 0);
  return {
    ...base,
    movedGb: round(sent, 1),
    stages: NAMES.map(([id, name], i) => ({
      id,
      name,
      seconds: round(secs[i], 1),
      share: round(secs[i] / total, 4),
    })),
    totalS: round(total, 1),
  };
}

export function clusterUpgrade(inputs: UpgradeInputs, hosts: number, turn: Turn): Cluster {
  const rest = ((inputs["used-fraction"] / 100) * hosts) / (hosts - 1);
  const base = {
    hosts,
    restMemoryShare: round(rest, 4),
    restMemoryFits: rest <= 1,
  };
  if (turn.totalS === null) {
    return { ...base, totalS: null, startsS: [], rebootShare: null, networkShare: null };
  }
  const total = turn.totalS;
  const share = (id: string) => turn.stages.find((s) => s.id === id)!.share;
  return {
    ...base,
    totalS: round(hosts * total, 1),
    startsS: Array.from({ length: hosts }, (_, i) => round(i * total, 1)),
    rebootShare: share("reboot"),
    networkShare: share("evacuate"),
  };
}

export function verdictId(turn: Turn, cluster: Cluster): string {
  if (!cluster.restMemoryFits) return "memory-does-not-fit";
  if (!turn.converges) return "never-converges";
  if (!turn.insideRepairTimer) return "past-repair-timer";
  return "converges";
}

// --- drawing -----------------------------------------------------------------

export interface Bar {
  host: number; // 1-based
  stage: string;
  name: string;
  x: number;
  width: number;
  seconds: number;
}

// One row a host, on one time axis: host 2 starts where host 1 ends.
export function bars(turn: Turn, cluster: Cluster, widthPx: number): Bar[] {
  if (cluster.totalS === null) return [];
  const scale = widthPx / cluster.totalS;
  const out: Bar[] = [];
  cluster.startsS.forEach((start, h) => {
    let t = start;
    for (const s of turn.stages) {
      out.push({
        host: h + 1,
        stage: s.id,
        name: s.name,
        x: t * scale,
        width: s.seconds * scale,
        seconds: s.seconds,
      });
      t += s.seconds;
    }
  });
  return out;
}

// Round tick marks for a span of seconds, in minutes: at most seven of them.
export function ticks(totalS: number): number[] {
  const minutes = totalS / 60;
  const step = [5, 10, 15, 30, 60, 120, 240, 480].find((s) => minutes / s <= 6) ?? 960;
  const out: number[] = [];
  for (let m = 0; m <= minutes; m += step) out.push(m);
  return out;
}

export function minutes(seconds: number): string {
  const m = seconds / 60;
  return `${m.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} min`;
}

export function duration(seconds: number): string {
  if (seconds < 90) return `${Math.round(seconds)} s`;
  if (seconds < 2 * 3600) return minutes(seconds);
  const h = seconds / 3600;
  return `${h.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} h`;
}

export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

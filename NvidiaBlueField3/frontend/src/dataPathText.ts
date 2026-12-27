/** Picking and formatting for the data-path panel (DCI-400). Every core count
 *  comes from the backend (app/datapath.py); nothing here recomputes one. */
import type { DataPathChoice, DataPathData, DataPathMix, DataPathPoint, DataPathSwitchRate } from "./types";

export function defaultChoice(data: DataPathData): DataPathChoice {
  return {
    mixId: data.defaultMixId,
    loadPct: data.defaultLoadPct,
    rateId: data.defaultSwitchRateId,
  };
}

export interface Picked {
  mix: DataPathMix;
  rate: DataPathSwitchRate;
  points: DataPathPoint[];
  index: number;
  point: DataPathPoint;
}

/** The served cell for a choice. An id the data does not hold falls back to
 *  the default, and a load between stops to the nearest stop. */
export function pick(data: DataPathData, choice: DataPathChoice): Picked {
  const mix =
    data.mixes.find((m) => m.id === choice.mixId) ??
    data.mixes.find((m) => m.id === data.defaultMixId) ??
    data.mixes[0];
  const rate =
    data.switchRates.find((r) => r.id === choice.rateId) ??
    data.switchRates.find((r) => r.id === data.defaultSwitchRateId) ??
    data.switchRates[0];
  const points = (mix.cases.find((c) => c.switchRateId === rate.id) ?? mix.cases[0]).points;
  let index = 0;
  points.forEach((p, i) => {
    if (Math.abs(p.loadPct - choice.loadPct) < Math.abs(points[index].loadPct - choice.loadPct)) {
      index = i;
    }
  });
  return { mix, rate, points, index, point: points[index] };
}

export interface BarSegment {
  id: "control" | "switching" | "encryption" | "tenant";
  label: string;
  /** Cores this task gets in the bar. */
  cores: number;
  /** Cores it would need to carry all of the traffic. Equal to ``cores``
   *  while the host keeps up. */
  needed: number;
  /** Share of the bar, 0 to 1. The four shares sum to 1. */
  share: number;
}

/** The host's cores as one bar. While the host keeps up the bar is the real
 *  split. When it is short the control plane keeps its cores, the two
 *  data-path tasks share the rest in proportion to what they need, and the
 *  tenant has none: the cores that do not exist are text, never a segment. */
export function barSegments(point: DataPathPoint, hostCores: number): BarSegment[] {
  const control = point.hostCoresNeeded - point.dataPathCores;
  const left = hostCores - control;
  const squeeze = point.shortfallCores > 0 ? left / point.dataPathCores : 1;
  const parts: [BarSegment["id"], string, number, number][] = [
    ["control", "Control software", control, control],
    ["switching", "Switching and firewall", point.switchingCores * squeeze, point.switchingCores],
    ["encryption", "Encryption", point.encryptionCores * squeeze, point.encryptionCores],
    ["tenant", "Left for the tenant", point.tenantCores, point.tenantCores],
  ];
  return parts.map(([id, label, cores, needed]) => ({
    id,
    label,
    cores,
    needed,
    share: cores / hostCores,
  }));
}

/** The key under the bar: what each segment holds, and what it needed when
 *  the host is short. */
export function keyText(segment: BarSegment): string {
  const got = coresText(segment.cores);
  if (Math.abs(segment.needed - segment.cores) < 1e-9) return `${segment.label}: ${got}`;
  return `${segment.label}: ${got} of ${coresText(segment.needed)} needed`;
}

export function coresText(cores: number): string {
  return cores.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

export function millionsText(perSecond: number): string {
  return `${(perSecond / 1e6).toLocaleString("en-US", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })} million`;
}

export function percentText(share: number): string {
  return `${Math.round(share * 100)}%`;
}

/** The mode table's cell for the what-if row. */
export function hostCoresCell(point: DataPathPoint, hostCores: number): string {
  if (point.shortfallCores > 0) {
    return `all ${hostCores}, ${coresText(point.shortfallCores)} short`;
  }
  return coresText(point.hostCoresNeeded);
}

/** One sentence a screen reader gets for the bar. */
export function barSummary(point: DataPathPoint, hostCores: number): string {
  if (point.shortfallCores > 0) {
    return (
      `${coresText(point.hostCoresNeeded)} cores needed, ${hostCores} in the host: ` +
      `${coresText(point.shortfallCores)} short`
    );
  }
  return (
    `${coresText(point.hostCoresNeeded)} of ${hostCores} host cores spent on infrastructure, ` +
    `${coresText(point.tenantCores)} left for the tenant`
  );
}

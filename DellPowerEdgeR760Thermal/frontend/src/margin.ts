import type { ConstantInfo, ServerConfig, SimState } from "./types";

// One throttle margin, computed once and drawn twice: as the bar in the
// instruments column and as the ring on the map. Both read this object, so
// they cannot disagree. Every limit comes from GET /api/constants.
export interface Margin {
  id: "cpu" | "gpu";
  name: string;
  regionIds: string[];
  tempC: number;
  limitC: number;
  marginC: number; // limit minus temperature; negative once past the limit
  used: number; // 0..1, the bar's fill
  remaining: number; // 0..1, the ring's arc; used + remaining = 1
  warn: boolean;
}

function one(
  id: Margin["id"],
  name: string,
  regionIds: string[],
  tempC: number,
  limitC: number,
  warnC: number,
): Margin {
  const used = Math.max(0, Math.min(1, tempC / limitC));
  const marginC = limitC - tempC;
  return { id, name, regionIds, tempC, limitC, marginC, used, remaining: 1 - used, warn: marginC < warnC };
}

export function throttleMargins(
  state: SimState | null,
  config: ServerConfig,
  constants: Record<string, ConstantInfo> | null,
): Margin[] {
  const cpu = constants?.cpu_throttle_c?.value;
  const gpu = constants?.gpu_throttle_c?.value;
  const warn = constants?.throttle_warn_margin_c?.value;
  if (!state || cpu == null || gpu == null || warn == null) return [];
  const out = [
    one("cpu", "CPU", config.sockets === 2 ? ["cpu1", "cpu2"] : ["cpu1"], state.cpuTempC, cpu, warn),
  ];
  // The GPU bar has always been shown; the ring is drawn only when a card
  // is fitted, so regionIds is empty otherwise.
  const hasGpu = config.gpusDoubleWide + config.accelsSingleWide > 0;
  out.push(one("gpu", "GPU", hasGpu ? ["gpu-riser"] : [], state.gpuTempC, gpu, warn));
  return out;
}

export function marginText(m: Margin): string {
  return m.marginC >= 0
    ? `${m.name} ${m.marginC.toFixed(1)} °C below its ${m.limitC} °C throttle limit`
    : `${m.name} ${(-m.marginC).toFixed(1)} °C over its ${m.limitC} °C throttle limit`;
}

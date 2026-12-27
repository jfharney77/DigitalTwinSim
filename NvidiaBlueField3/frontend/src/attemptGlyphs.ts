// DCI-201: the refusals, drawn. Pure helpers for DpuView: one arrow per thing
// root on the host tried, the Arm core gauge and the slow-path share. Every
// number drawn is a trace value.

import type { DpuRegion, HostAttempt, TenantState } from "./types";

// Where each channel would reach if the card let it through. NVIDIA names
// these operations but publishes no map of them, so this table is the twin's
// reading: RShim and a firmware flash both go to the DPU's management
// controller, port ownership to the ports, the counters and the tracer to the
// packet pipeline, and the tenant's packets into that pipeline.
export const CHANNEL_REGION: Record<HostAttempt["channel"], string> = {
  rshim: "dpu-bmc",
  "fw-flash": "dpu-bmc",
  "port-owner": "network-ports",
  counters: "hw-pipeline",
  tracer: "hw-pipeline",
  traffic: "hw-pipeline",
};

export function channelTarget(channel: HostAttempt["channel"]): string {
  return CHANNEL_REGION[channel];
}

export type SeenAttempt = HostAttempt & { now: boolean };

// Every attempt made up to the cursor: an arrow stays (dimmed) once drawn.
export function attemptsSoFar(trace: TenantState[], cursor: number): SeenAttempt[] {
  return trace
    .slice(0, cursor + 1)
    .flatMap((s, i) => s.attempts.map((a) => ({ ...a, now: i === cursor })));
}

export interface AttemptArrow {
  id: string;
  // Where it starts on the host OS block and every corner to its end.
  points: [number, number][];
  outcome: HostAttempt["outcome"];
  stopped: boolean; // ends in a stop bar
  now: boolean;
  label: { x: number; y: number };
}

const TRUNK_X = 17; // the gap between the host's processors and memory
const FIRST_LANE = 31;
const LANE = 2.4;

// One lane per attempt, in the order made, fanned down a shared trunk from the
// host OS. A refused attempt ends at the host-side edge of the PCIe link. A
// dropped packet does cross the link, as every packet does, and ends inside
// the card at the pipeline. An allowed one runs on to what it reaches.
export function attemptArrows(attempts: SeenAttempt[], regions: DpuRegion[]): AttemptArrow[] {
  const by = (id: string) => regions.find((r) => r.id === id);
  const os = by("host-os");
  const link = by("pcie-link");
  if (!os || !link) return [];
  return attempts.map((a, i) => {
    const y = FIRST_LANE + i * LANE;
    const points: [number, number][] = [
      [TRUNK_X, os.y + os.h],
      [TRUNK_X, y],
      [link.x, y],
    ];
    const to = by(channelTarget(a.channel));
    if (a.outcome !== "refused" && to) {
      const beyond = link.x + link.w + 1.5;
      points.push([beyond, y]);
      if (a.channel === "port-owner") {
        // under the pipeline, in the gap above the controller, then up
        const gapY = to.y + to.h + 2;
        points.push([beyond, gapY], [to.x + to.w / 2, gapY], [to.x + to.w / 2, to.y + to.h]);
      } else {
        const slot = { rshim: 0.25, "fw-flash": 0.75, counters: 0.2, tracer: 0.45, traffic: 0.75 }[a.channel];
        const ty = to.y + to.h * slot;
        points.push([beyond, ty], [to.x, ty]);
      }
    }
    return {
      id: a.id,
      points,
      outcome: a.outcome,
      stopped: a.outcome === "refused" || a.outcome === "dropped",
      now: a.now,
      label: { x: link.x - 0.6, y: y - 0.45 },
    };
  });
}

// Short names at three reading levels; 2 falls to 1 and 4 to 5, as prose does.
const NAMES: Record<string, [novice: string, standard: string, expert: string]> = {
  "push-dpu-image": ["new software", "RShim image", "RShim"],
  "flash-firmware": ["new firmware", "firmware flash", "fw flash"],
  "take-port-ownership": ["own the ports", "port owner", "port-own"],
  "read-counters": ["read meters", "counters", "ctrs"],
  "start-tracer": ["spy on it", "tracer", "tracer"],
  "forbidden-traffic": ["bad packets", "forbidden traffic", "x-tenant"],
};

export function attemptLabel(a: HostAttempt, level = 3): string {
  const names = NAMES[a.id];
  const name = names ? names[level < 3 ? 0 : level > 3 ? 2 : 1] : a.label;
  return `${name} · ${a.outcome}`;
}

export function armCells(busy: number, total: number): boolean[] {
  return Array.from({ length: total }, (_, i) => i < busy);
}

// Of the host's packets, the share that ever touched the Arm cores.
export function slowPathShare(s: Pick<TenantState, "packetsViaArm" | "packetsFromHost">): number {
  return s.packetsFromHost > 0 ? s.packetsViaArm / s.packetsFromHost : 0;
}

export function slowPathLabel(s: Pick<TenantState, "packetsViaArm" | "packetsFromHost">): string {
  const n = (v: number) => v.toLocaleString("en-US");
  return `${n(s.packetsViaArm)} of ${n(s.packetsFromHost)} via Arm (one per new flow)`;
}

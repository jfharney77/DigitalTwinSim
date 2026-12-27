// Pure helpers for the backup page: look a build up in the engine's grid,
// say a duration in the unit a person would, name a binding, and pose the
// drive arms for a phase. No React, no fetch; unit-tested with `npm test`.

export type Stage = "ingest" | "restore" | "verify";
export type Binding = "disks-sequential" | "disks-seek" | "network" | "processor";

export interface BuildKey {
  processor: string;
  stripKib: number;
  nicGbe: number;
  ports: number;
  verifyReaders: number;
}

export interface BuildTimes extends BuildKey {
  ingestMinutes: number;
  restoreHoursPerTb: number;
  verifyDays: number;
  ingestBinding: Binding;
  restoreBinding: Binding;
  verifyBinding: Binding;
  cpuPeakCores: number;
  cpuBoundStages: number;
}

export const PROCESSORS = ["9015", "9135", "9255", "9335"] as const;
export const STRIPS_KIB = [64, 256, 1024] as const;
export const NICS_GBE = [1, 10, 25] as const;
export const PORTS = [1, 2] as const;
export const READERS = [1, 4, 16, 32] as const;

export function sameBuild(a: BuildKey, b: BuildKey): boolean {
  return (
    a.processor === b.processor &&
    a.stripKib === b.stripKib &&
    a.nicGbe === b.nicGbe &&
    a.ports === b.ports &&
    a.verifyReaders === b.verifyReaders
  );
}

/** The engine's row for a build, or null when the grid does not hold it. */
export function findBuild<T extends BuildKey>(rows: readonly T[], key: BuildKey): T | null {
  return rows.find((r) => sameBuild(r, key)) ?? null;
}

/** Hours as a person would say them: minutes under an hour, days from two days up. */
export function duration(hours: number): string {
  if (hours < 1) return `${(hours * 60).toFixed(1)} minutes`;
  if (hours < 48) return `${hours.toFixed(2)} hours`;
  return `${(hours / 24).toFixed(2)} days`;
}

export function stripLabel(kib: number): string {
  return kib >= 1024 ? `${kib / 1024} MiB` : `${kib} KiB`;
}

const BINDING_LABEL: Record<Binding, string> = {
  "disks-sequential": "disks, streaming",
  "disks-seek": "disks, seeking",
  network: "network link",
  processor: "processor",
};

export function bindingLabel(b: Binding): string {
  return BINDING_LABEL[b];
}

/** Which of the three times a build changes against another: the page says so in words. */
export function changed(a: BuildTimes, b: BuildTimes): Stage[] {
  const out: Stage[] = [];
  if (a.ingestMinutes !== b.ingestMinutes) out.push("ingest");
  if (a.restoreHoursPerTb !== b.restoreHoursPerTb) out.push("restore");
  if (a.verifyDays !== b.verifyDays) out.push("verify");
  return out;
}

export type ArmPose = "parked" | "steady" | "scattered";

/** How the drive arms are drawn in a phase: together when writing in order, scattered when seeking. */
export function armPose(phase: string): ArmPose {
  if (phase === "ingest") return "steady";
  if (phase === "restore" || phase === "verify") return "scattered";
  return "parked";
}

/**
 * The angle of one drive's arm, in degrees from its parked position. Steady:
 * every arm at the same angle, advancing with the step. Scattered: a
 * different angle per drive and per step, from a fixed integer hash, so the
 * picture is the same on every render (no randomness, no animation).
 */
export function armAngle(pose: ArmPose, drive: number, step: number): number {
  if (pose === "parked") return 0;
  if (pose === "steady") return 12 + ((step * 7) % 18);
  const h = ((drive + 1) * 2654435761 + (step + 1) * 40503) >>> 0;
  return 6 + (h % 37);
}

/** How many of `cores` core marks to light for a busy-core count: any work lights at least one. */
export function litCores(busy: number, cores: number): number {
  if (busy <= 0) return 0;
  return Math.min(cores, Math.max(1, Math.round(busy)));
}

// What a traffic pattern draws on the mesh: the visible stretch of a link
// between two blocks, where its arrowheads sit, and the caption under the map.
// Pure, so it is tested under Node (test/linkUse.test.ts).
import type { TenantSplit, TrafficPattern } from "./types";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Arrow {
  x: number;
  y: number;
  angle: number; // degrees; 0 points right
}

// The fractions of the line a->b (centre to centre) that are outside both
// blocks, so an arrowhead placed between them is not hidden under a GPU.
export function visibleSpan(a: Box, b: Box): [number, number] {
  const dx = b.x + b.w / 2 - (a.x + a.w / 2);
  const dy = b.y + b.h / 2 - (a.y + a.h / 2);
  const edge = (box: Box) =>
    Math.min(
      dx === 0 ? Infinity : box.w / 2 / Math.abs(dx),
      dy === 0 ? Infinity : box.h / 2 / Math.abs(dy),
    );
  return [edge(a), 1 - edge(b)];
}

// One arrowhead per used direction: forward (a to b) sits 0.7 along the
// visible stretch and points at b, backward 0.3 along and points at a.
export function arrows(a: Box, b: Box, forward: boolean, backward: boolean): Arrow[] {
  const ax = a.x + a.w / 2;
  const ay = a.y + a.h / 2;
  const dx = b.x + b.w / 2 - ax;
  const dy = b.y + b.h / 2 - ay;
  const [from, to] = visibleSpan(a, b);
  const toward = (Math.atan2(dy, dx) * 180) / Math.PI;
  const at = (share: number, angle: number): Arrow => {
    const t = from + (to - from) * share;
    return { x: ax + dx * t, y: ay + dy * t, angle };
  };
  return [
    ...(forward ? [at(0.7, toward)] : []),
    ...(backward ? [at(0.3, toward + 180)] : []),
  ];
}

const gbps = (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: 1 });

export function patternCaption(
  pattern: TrafficPattern,
  meshLinks: number,
  pairGbps: number,
  gpuFabricGbps: number,
): string {
  const perGpu = Math.round(gpuFabricGbps / pairGbps);
  const sends = Math.round(pattern.gpuEgressShare * perGpu);
  const who = pattern.id === "pair" ? "each of the two talking GPUs" : "each GPU";
  return (
    `${pattern.label}: ${pattern.linksUsed} of ${meshLinks} links, ${who} sends on ` +
    `${sends} of ${perGpu} (${gbps(pattern.gpuEgressGbps)} of ${gbps(gpuFabricGbps / 2)} GB/s each way).`
  );
}

// One colour per job, in job order. The map's background is dark in both
// themes, so these are fixed; the table under the map names each job's GPUs.
export const JOB_COLOURS = ["#4cc2ff", "#ffb454", "#7ee08a", "#e48bf0"];

// Which job (by index) owns each link: the job holding both its ends. A link
// that crosses jobs is absent.
export function linkJobs(
  split: TenantSplit,
  links: { id: string; a: string; b: string }[],
): Map<string, number> {
  const jobOf = new Map(split.jobs.flatMap((job, i) => job.gpus.map((g) => [g, i] as const)));
  return new Map(
    links.flatMap((l) => {
      const job = jobOf.get(l.a);
      return job !== undefined && job === jobOf.get(l.b) ? [[l.id, job] as const] : [];
    }),
  );
}

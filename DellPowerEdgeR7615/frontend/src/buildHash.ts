import type { BuildRequest } from "./types";

// #build=<cpu>/<dimmMts>/<dimmGb>/<chassis>/<rear 1|0>/<riser>/<gpu>/<count>/<fans>/<heatsink>
// loads that build into the build panel. Ids are checked by the backend: an
// unknown one is a 404 the page shows as an error.
export function buildHash(b: BuildRequest): string {
  return `build=${b.cpu}/${b.dimmMts}/${b.dimmGb}/${b.chassis}/${b.rear ? 1 : 0}/${b.riser}/${b.gpu}/${b.gpuCount}/${b.fans}/${b.heatsink}`;
}

export function buildFromHash(hash: string): BuildRequest | null {
  const m = hash.match(
    /^#build=([a-z0-9]+)\/(\d+)\/(\d+)\/([a-z0-9]+)\/([01])\/([a-z0-9-]+)\/([a-z0-9]+)\/(\d)\/([a-z-]+)\/([a-z-]+)$/,
  );
  if (!m) return null;
  return {
    cpu: m[1],
    dimmMts: Number(m[2]),
    dimmGb: Number(m[3]),
    chassis: m[4],
    rear: m[5] === "1",
    riser: m[6],
    gpu: m[7],
    gpuCount: Number(m[8]),
    fans: m[9],
    heatsink: m[10],
  };
}

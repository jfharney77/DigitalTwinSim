import type { BuildRequest } from "./types";

// #build=<tdp>/<config>/<rear 1|0>/<gpu>/<dimmGb>/<boss>/<psus>/<roomC>
// opens the trace page on that build. Ids are checked by the backend: an
// unknown one is a 404 the page shows as an error. A trailing &fail=1 (or
// #fail=1 alone, for the default build) also stops one fan.
export function buildHash(b: BuildRequest): string {
  return `build=${b.tdp}/${b.config}/${b.rear ? 1 : 0}/${b.gpu}/${b.dimmGb}/${b.boss}/${b.psus}/${b.roomC}`;
}

export function buildFromHash(hash: string): BuildRequest | null {
  const m = hash.replace(/&fail=1$/, "").match(/^#build=(\d+)\/([a-z0-9-]+)\/([01])\/([a-z0-9]+)\/(\d+)\/([a-z0-9]+)\/(\d)\/(\d+)$/);
  if (!m) return null;
  return {
    tdp: Number(m[1]),
    config: m[2],
    rear: m[3] === "1",
    gpu: m[4],
    dimmGb: Number(m[5]),
    boss: m[6],
    psus: Number(m[7]),
    roomC: Number(m[8]),
  };
}

export function failFromHash(hash: string): boolean {
  return /^#(fail=1|build=.*&fail=1)$/.test(hash);
}

export function sameBuild(a: BuildRequest | null, b: BuildRequest | null): boolean {
  return !!a && !!b && buildHash(a) === buildHash(b);
}

import type { BuildRequest } from "./types";

// #build=<cpu>/<dimm>/<config>/<boss 1|0>/<gpus>/<psus> loads that build into
// the build panel. Ids are checked by the backend: an unknown one is a 404
// the page shows as an error.
export function buildHash(b: BuildRequest): string {
  return `build=${b.cpu}/${b.dimm}/${b.config}/${b.boss ? 1 : 0}/${b.gpus}/${b.psus}`;
}

export function buildFromHash(hash: string): BuildRequest | null {
  const m = hash.match(/^#build=([A-Za-z0-9+]+)\/([0-9-]+)\/([a-z0-9]+)\/([01])\/(\d)\/(\d)$/);
  if (!m) return null;
  return {
    cpu: decodeURIComponent(m[1]),
    dimm: m[2],
    config: m[3],
    boss: m[4] === "1",
    gpus: Number(m[5]),
    psus: Number(m[6]),
  };
}

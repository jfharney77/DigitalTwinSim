import type { BuildRequest } from "./types";

// #build=<gpu>/<cpu>/<inlet °C>/<altitude m> loads that build and room into
// the build panel. Ids and ranges are checked by the backend: an unknown id
// is a 404 and an out-of-range room a 422, which the page shows as an error.
export function buildHash(b: BuildRequest): string {
  return `build=${b.gpu}/${b.cpu}/${b.inletC}/${b.altitudeM}`;
}

export function buildFromHash(hash: string): BuildRequest | null {
  const m = hash.match(/^#build=(\d+)\/([A-Za-z0-9]+)\/(\d+)\/(\d+)$/);
  if (!m) return null;
  return { gpu: m[1], cpu: m[2], inletC: Number(m[3]), altitudeM: Number(m[4]) };
}

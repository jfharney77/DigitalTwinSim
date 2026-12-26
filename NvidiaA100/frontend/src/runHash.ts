import type { MatmulRequest } from "./types";

// #mm=<k>/<signs>/<n> loads that matmul into the run panel. The values are
// checked by the backend: one off the options is a 404 the page shows.
export function runHash(r: MatmulRequest): string {
  return `mm=${r.k}/${r.signs}/${r.n}`;
}

export function runFromHash(hash: string): MatmulRequest | null {
  const m = hash.match(/^#mm=(\d+)\/(mixed|positive)\/(\d+)$/);
  if (!m) return null;
  return { k: Number(m[1]), signs: m[2], n: Number(m[3]) };
}

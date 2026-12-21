import type { BoardRequest } from "./types";

// #board=<dimms>/<dimmGb>/<cpu> loads that board into the panel. The backend
// checks the ids: an unknown one is a 404 the page shows as an error.
export function boardHash(b: BoardRequest): string {
  return `board=${b.dimms}/${b.dimmGb}/${b.cpu}`;
}

export function boardFromHash(hash: string): BoardRequest | null {
  const m = hash.match(/^#board=(\d+)\/(\d+)\/([0-9A-Z]+)$/);
  return m ? { dimms: Number(m[1]), dimmGb: Number(m[2]), cpu: m[3] } : null;
}

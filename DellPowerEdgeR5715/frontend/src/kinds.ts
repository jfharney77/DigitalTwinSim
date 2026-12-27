import type { RegionKind } from "./types";

// Every region kind the map draws, in legend order. The colours come from the
// shared palette by kind family (packages/twin-ui, scripts/gen_palette.py).
export const KINDS: readonly RegionKind[] = [
  "storage",
  "cooling",
  "controller",
  "cpu",
  "dimm",
  "riser",
  "nic",
  "boot",
  "power",
];

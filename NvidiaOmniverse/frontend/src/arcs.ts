import type { ArcKind } from "./types";

// File names for the layer ids the trace carries. The last three are files
// the map does not draw as rows.
export const FILE_NAME: Record<string, string> = {
  "layer-root": "cell.usda",
  "layer-review": "review.usda",
  "layer-sim": "sim.usda",
  "layer-layout": "layout.usda",
  "layer-asset": "robot.usd",
  "layer-geom": "robot_geom.usdc",
  "layer-flat": "cell_flat.usda",
  "layer-safety": "safety.usda",
};

// The arc a value arrived by, with its letter in LIVERPS.
export const ARC_LABEL: Record<ArcKind, string> = {
  local: "local (L)",
  inherit: "inherited (I)",
  variant: "variant (V)",
  reference: "reference (R)",
  payload: "payload (P)",
  specialize: "specialized (S)",
};

// "1.5 from sim.usda, local (L)": one composed value and where it came from.
export function sourceLine(layer: string | null, arc: ArcKind | null): string {
  if (!layer || !arc) return "no opinion";
  return `${FILE_NAME[layer] ?? layer} · ${ARC_LABEL[arc]}`;
}

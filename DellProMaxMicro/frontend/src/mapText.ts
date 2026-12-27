import type { RegionKind } from "./types";

// The map's kinds, labels and captions for this twin. PowerMapView reads them,
// so the renderer itself carries no product words.

export const ALL_KINDS: readonly RegionKind[] = [
  "mains",
  "adapter",
  "peripheral",
  "dcin",
  "usb",
  "cpu",
  "gpu",
  "memory",
  "storage",
  "cooling",
  "regulator",
];

export const KIND_LABEL: Record<RegionKind, string> = {
  mains: "wall outlet",
  adapter: "external adapter",
  peripheral: "devices the ports feed",
  dcin: "DC in",
  usb: "USB ports",
  cpu: "processor and cooler",
  gpu: "workstation card",
  memory: "memory",
  storage: "M.2 SSD",
  cooling: "shared intake or exhaust",
  regulator: "board and regulators",
};

export const MAP_LABEL =
  "Pro Max Micro side elevation: the wall, the adapter and charging devices outside, and inside the chassis two chips between one intake and one exhaust";

export const MAP_CAPTION = "OUTSIDE: wall, adapter, devices · DASHED: the 2.91-litre chassis, no power supply inside";

import type { RegionKind } from "./types";

// The map's kinds, labels and captions for this twin. PowerMapView reads them,
// so the renderer itself carries no product words.

export const ALL_KINDS: readonly RegionKind[] = [
  "environment",
  "shell",
  "seal",
  "display",
  "cpu",
  "fan",
  "battery",
  "platform",
];

export const KIND_LABEL: Record<RegionKind, string> = {
  environment: "outside the tablet",
  shell: "outer shell",
  seal: "sealed edge",
  display: "panel and backlight",
  cpu: "processor",
  fan: "sealed blower",
  battery: "battery",
  platform: "memory, SSD, radios",
};

export const MAP_LABEL =
  "Pro Rugged 12 Tablet heat map: the sun above and the air below, and a sealed shell closing a box around every part that makes heat";

export const MAP_CAPTION = "SUN ABOVE, AIR BELOW — every watt inside leaves through the shell";

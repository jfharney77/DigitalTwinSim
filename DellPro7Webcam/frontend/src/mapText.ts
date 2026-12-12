import type { RegionKind } from "./types";

// The map's kinds, labels and captions for this twin. PowerMapView reads them,
// so the renderer itself carries no product words.

export const ALL_KINDS: readonly RegionKind[] = [
  "environment",
  "subject",
  "optics",
  "sensor",
  "processor",
  "audio",
  "security",
  "interface",
  "host",
];

export const KIND_LABEL: Record<RegionKind, string> = {
  environment: "room light",
  subject: "the face",
  optics: "lens",
  sensor: "image sensor",
  processor: "image processor",
  audio: "microphones",
  security: "Windows Hello",
  interface: "USB-C",
  host: "the computer on the call",
};

export const MAP_LABEL =
  "Pro 7 Webcam light path, left to right: room light and a lamp on a face, the f/2.0 lens, the STARVIS sensor, the image processor, USB-C and the computer";

export const MAP_CAPTION = "LIGHT PATH: room → face → lens → sensor → processor → USB-C → computer";

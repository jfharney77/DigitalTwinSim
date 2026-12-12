// Everything on the trace page that belongs to this twin rather than to the
// rule-explorer shell: the endpoint, the words, the region kinds' names.
import type { RegionKind } from "./types";

export const TWIN = {
  title: "Dell PowerEdge R360",
  trace: "/closet",
  tracePage: "Closet and rules",
  buildHeading: "The build",
  verdictHeading: "What the room allows",
  hint:
    "Highlighted blocks are the parts doing work, or being judged, at this step. " +
    "Every verdict is a Dell rule with its source; the closet's constants are " +
    "illustrative and marked estimated. Click a block to pin what it is; the full " +
    "tour lives under Guided tour.",
  playbackNote:
    "The trace is a fixed sequence computed by the backend; Run only plays it back. " +
    "The first four steps happen on the order form, the rest in the closet after its " +
    "cooling stops.",
  catalogIntro:
    "The R360 is built to order, and almost every choice on the order is also a " +
    "choice about the room: the processor, the riser or boot module, a GPU, a card " +
    "and the supplies each decide whether the server may live above 35 °C, and the " +
    "outlet decides the supply.",
  stageAspect: 105 / 75,
  mapFront: "BOTTOM: the front, where the closet's air comes in",
  mapRear: "TOP: the rear, supplies and cards",
};

export const KIND_LABEL: Record<RegionKind, string> = {
  cpu: "processor",
  heatsink: "heat sink",
  dimm: "DDR5 UDIMM slots",
  cooling: "fan positions",
  storage: "front drive cage",
  riser: "butterfly riser",
  boot: "BOSS-N1 boot module",
  gpu: "NVIDIA A2 GPU slot",
  raid: "PERC slot",
  network: "LAN on motherboard",
  management: "iDRAC9",
  power: "power supplies",
};

export const KINDS = Object.keys(KIND_LABEL) as RegionKind[];

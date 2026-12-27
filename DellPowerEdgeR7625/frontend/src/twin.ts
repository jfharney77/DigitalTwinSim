// Everything on the trace page that belongs to this twin rather than to the
// rule-explorer shell: the endpoint, the words, the region kinds' names.
import type { RegionKind } from "./types";

export const TWIN = {
  title: "Dell PowerEdge R7625",
  trace: "/build",
  tracePage: "Sockets and rules",
  buildHeading: "The starting build",
  verdictHeading: "What Dell's rows allow",
  hint:
    "Highlighted blocks are the parts each change touches; faint dotted blocks are " +
    "wired to an empty socket. Every verdict is a Dell row with its source. Click a " +
    "block to pin what it is; the full tour lives under Guided tour.",
  playbackNote:
    "The trace is a fixed sequence computed by the backend; Run only plays it back. " +
    "Each step is one change to the order, judged by the manual's tables.",
  catalogIntro:
    "The R7625 is built to order, and most choices on the order depend on how many " +
    "sockets are filled: the riser configuration, the memory and any GPU are wired to " +
    "one processor or the other, and the room then limits the processor, the DIMMs and " +
    "the GPUs again.",
  stageAspect: 105 / 75,
  mapFront: "BOTTOM: the front drive cage",
  mapRear: "TOP: the rear, risers and supplies",
};

export const KIND_LABEL: Record<RegionKind, string> = {
  cpu: "EPYC socket",
  dimm: "DDR5 RDIMM slots",
  cooling: "fan wall",
  storage: "front drive cage",
  rear: "rear drive module",
  riser: "riser",
  network: "OCP NIC 3.0",
  management: "iDRAC9",
  power: "power supplies",
};

export const KINDS = Object.keys(KIND_LABEL) as RegionKind[];

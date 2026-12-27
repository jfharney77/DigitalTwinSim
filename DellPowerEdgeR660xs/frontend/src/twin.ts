// Everything on the trace page that belongs to this twin rather than to the
// rule-explorer shell: the endpoint, the words, the region kinds' names.
import type { RegionKind } from "./types";

export const TWIN = {
  title: "Dell PowerEdge R660xs",
  trace: "/climb",
  tracePage: "Altitude and classes",
  buildHeading: "The build",
  verdictHeading: "What Dell's tables allow",
  hint:
    "Highlighted blocks are what each step reads. Every class line is Dell's table " +
    "arithmetic; the thermal tables were read through a summarising reader and are " +
    "marked so. Click a block to pin what it is; the full tour lives under Guided tour.",
  playbackNote:
    "The trace is a fixed sequence computed by the backend; Run only plays it back. " +
    "Each step carries the same build one altitude higher.",
  catalogIntro:
    "The R660xs's class is bought with two choices: what sits at the front and how " +
    "hot the processors run. What that class is worth then depends on the site's altitude.",
  stageAspect: 105 / 75,
  mapFront: "BOTTOM: the front, where the room's air comes in",
  mapRear: "TOP: the rear, risers and supplies",
};

export const KIND_LABEL: Record<RegionKind, string> = {
  cpu: "EPYC socket",
  dimm: "DDR5 RDIMM slots",
  cooling: "fan wall",
  storage: "front drive cage",
  rear: "rear drive module",
  riser: "PCIe risers",
  network: "OCP NIC 3.0",
  management: "iDRAC9",
  power: "power supplies",
};

export const KINDS = Object.keys(KIND_LABEL) as RegionKind[];

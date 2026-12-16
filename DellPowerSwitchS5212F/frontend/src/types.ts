import type { Viz } from "@twinsim/twin-ui";
// Wire types for the S5212F-ON tandem-tray visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "spine"
  | "uplink"
  | "switch"
  | "power"
  | "interconnect"
  | "backup"
  | "tray"
  | "server";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo: Photo | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface OpenQuestion {
  title: string;
  detail: string;
}

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FabricPhase =
  | "off"
  | "power"
  | "nos"
  | "ports"
  | "vlt"
  | "serve"
  | "burst"
  | "fail"
  | "serve-degraded"
  | "replace"
  | "steady";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  switchesUp: string[];
  switchesForwarding: string[];
  pairFormed: boolean;
  portsUp25: number;
  portsUp100: number;
  downGbps: number;
  upGbps: number;
  oversubscription: number;
  vltLinkPorts: number;
  serversDualHomed: number;
  serversSingleHomed: number;
  serverGbpsEach: number;
  serversDown: number;
  singleSwitchServersDown: number;
  switchWatts: number;
  bufferUsedMb: number;
  burstAbsorbMs: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface Arithmetic {
  sfp28Ports: number;
  sfp28Gbps: number;
  qsfp28Ports: number;
  qsfp28Gbps: number;
  servers: number;
  vltLinkPorts: number;
  downGbps: number;
  upGbpsAlone: number;
  upGbpsPaired: number;
  oversubscriptionAlone: number;
  oversubscriptionPaired: number;
  portCapacityGbps: number;
  publishedCapacityGbps: number;
  bufferMb: number;
  incastSenders: number;
  burstAbsorbMs: number;
}

export interface FabricResponse {
  trace: FabricState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export interface CatalogOption {
  id: string;
  name: string;
  summary: string;
  details: string;
}

export interface CatalogCategory {
  id: string;
  name: string;
  blurb: string;
  limits: string;
  regionIds: string[];
  options: CatalogOption[];
}

export interface UseCaseItem {
  categoryId: string;
  optionId: string;
  qty: number;
  rationale: string;
}

export interface UseCase {
  id: string;
  title: string;
  summary: string;
  narrative: string[];
  config: UseCaseItem[];
  outcomes: Stat[];
}

// GET /api/buffer: one burst into one port. fillTimeMs is null when the
// buffer never fills.
export interface BufferPlan {
  receiver: "server" | "uplink";
  servers: number;
  uplinks: number;
  burstMs: number;
  ingressGbps: number;
  egressGbps: number;
  fillTimeMs: number | null;
  wantedMb: number;
  parkedMb: number;
  droppedMb: number;
  outcome: "never" | "fits" | "drops";
}

export interface BufferResponse {
  burstMs: number;
  plans: BufferPlan[];
  examples: { label: string; plan: BufferPlan }[];
  bufferMb: number;
  verdicts: Record<BufferPlan["outcome"], string>;
  notes: string[];
}

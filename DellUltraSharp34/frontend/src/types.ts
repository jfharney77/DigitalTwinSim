import type { Viz } from "@twinsim/twin-ui";
// Wire types for the UltraSharp 34 daisy-chain twin. These mirror backend/app/models.py
// (snake_case there, camelCase on the wire).

export type RegionKind =
  | "client"
  | "thunderbolt"
  | "hub"
  | "network"
  | "drive"
  | "scaler"
  | "panel"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface LinkRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // "desk", "cable", "monitor-a" or "monitor-b". The renderer outlines each
  // monitor from this field.
  zone: string;
  photo: Photo | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "all" | "video" | "usb" | "power";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface LinkAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: LinkRegion[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ChainPhase =
  | "standby"
  | "one"
  | "hub"
  | "chain"
  | "squeeze"
  | "split"
  | "charge"
  | "usbc_host";

export interface ChainState {
  step: number;
  phase: ChainPhase;
  label: string;
  description: string;
  activeRegions: string[];
  host: "thunderbolt" | "usb-c";
  cablesToLaptop: number;
  displaysSeen: number;
  panelAHz: number;
  panelBHz: number;
  bitsPerColour: number;
  panelAGbps: number;
  panelBGbps: number;
  streamsGbps: number;
  reservedAGbps: number;
  reservedBGbps: number;
  reservedGbps: number;
  secondarySupported: "n/a" | "yes" | "no";
  linkGbps: number;
  leftForDataGbps: number;
  hubAskedGbps: number;
  hubDeliveredGbps: number;
  ethernetGbps: number;
  usbCopyGbps: number;
  powerDeliveryW: number;
  monitorW: number;
  wallAtLeastW: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface GuideRow {
  id: string;
  host: string;
  hostLabel: string;
  secondCable: string;
  primary: string;
  secondary: string;
  tunnelPredicts: string;
  mstPredicts: string;
  tunnelAgrees: boolean;
  mstAgrees: boolean;
}

export interface StreamRow {
  id: string;
  label: string;
  refreshHz: number;
  bitsPerColour: number;
  clockMhz: number;
  streamGbps: number;
  connection: string;
  reservedGbps: number;
  twoReservedGbps: number;
  twoFit: boolean;
  guideSays: string;
}

export interface ModelPick {
  chosen: string;
  tunnelRowsAgree: number;
  mstRowsAgree: number;
  rows: number;
  reason: string;
}

export interface PowerLedger {
  monitorW: number;
  laptopW: number;
  thunderboltDownW: number;
  usbCDownW: number;
  listedW: number;
  maxW: number;
  unlistedW: number;
}

export interface ChainResponse {
  trace: ChainState[];
  viz: Viz | null;
  guide: GuideRow[];
  streams: StreamRow[];
  model: ModelPick;
  power: PowerLedger;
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

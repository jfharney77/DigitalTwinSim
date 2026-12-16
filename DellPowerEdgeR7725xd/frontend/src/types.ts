import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R7725xd visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "dimm"
  | "network"
  | "riser"
  | "boot"
  | "management"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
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

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type Phase =
  | "idle"
  | "client-burst"
  | "saturate"
  | "drive-fail"
  | "rebuild"
  | "steady";

export interface BandwidthState {
  step: number;
  phase: Phase;
  label: string;
  description: string;
  activeRegions: string[];
  failedRegions: string[];
  healthyDrives: number;
  clientGbps: number;
  driveReadGbps: number;
  driveSideGbps: number;
  pcieGbps: number;
  pcieCeilingGbps: number;
  wireGbps: number;
  wireCeilingGbps: number;
  rebuildGbps: number;
  rebuildGbpsOnWire: number;
  headroomGbps: number;
  driveToWireRatio: number;
  rebuiltPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface LaneQuestion {
  driveLanes: number;
  slotLanes: number;
  asked: number;
  offered: number;
  short: number;
  decided: boolean;
  statement: string;
  readings: { id: string; statement: string }[];
}

export interface Layout {
  id: string;
  name: string;
  drives: number;
  driveSideGbps: number;
  wireGbps: number;
  ratio: number;
  basis: string;
}

export interface RebuildChoice {
  id: string;
  name: string;
  rebuildGbps: number;
  onWireGbps: number;
  clientGbps: number;
  hours: number;
}

export interface BandwidthResponse {
  trace: BandwidthState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
  lanes: LaneQuestion;
  layouts: Layout[];
  rebuilds: RebuildChoice[];
  thresholdGbps: number;
  thresholdNote: string;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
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

export type ReplicaNetwork = "shared" | "separate";

export interface IngestState {
  step: number;
  phase: "idle" | "write-burst" | "wire-full" | "steady";
  label: string;
  description: string;
  activeRegions: string[];
  failedRegions: string[];
  clientWriteGbps: number;
  replicaGbps: number;
  wireInGbps: number;
  wireOutGbps: number;
  replicaNetInGbps: number;
  replicaNetOutGbps: number;
  wireCeilingGbps: number;
  driveWriteGbps: number;
  driveWriteCeilingGbps: number;
  driveWritePercent: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface IngestResponse {
  kind: "ingest";
  trace: IngestState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
  copies: number;
  network: ReplicaNetwork;
  readCeilingGbps: number;
  writeCeilingGbps: number;
  ceilings: { id: string; name: string; sharedGbps: number; separateGbps: number }[];
  pathNote: string;
  driveNote: string;
}

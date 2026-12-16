import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R7725 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "numanode"
  | "dimm"
  | "cpu"
  | "cxllink"
  | "cxlmemory"
  | "riser"
  | "storage"
  | "boot"
  | "network"
  | "management"
  | "cooling"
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

export type MemoryPhase =
  | "off"
  | "power"
  | "post"
  | "enumerate"
  | "boot"
  | "fill"
  | "spill"
  | "tier"
  | "steady";

export interface MemoryState {
  step: number;
  phase: MemoryPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  memoryOnlineGb: number;
  numaNodes: number;
  cpulessNodes: number;
  residentDimmGb: number;
  residentCxlGb: number;
  hotInCxlGb: number;
  migratedGb: number;
  swappedToDiskGb: number;
  applicationChanges: number;
  cxlAccessPercent: number;
  meanAccessNs: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only on the drive-heat scenarios (DCI-178).
  thermal?: ThermalBlock | null;
}

export interface ThermalPoint {
  airflowCfm: number;
  fanWatts: number;
  driveWatts: number;
  throughputPercent: number;
  driveTempC: number;
  cpuTempC: number;
  preheatKelvin: number;
  binds: "drives" | "processors";
  throttled: boolean;
}

export interface ThermalBlock {
  ambientC: number;
  driveCount: number;
  driveDemandWatts: number;
  crossoverWatts: number;
  coolDrives: ThermalPoint;
  holdFans: ThermalPoint;
  note: string;
}

export interface ThermalSummary {
  ambientC: number;
  crossoverWatts: number;
  crossoverCfm: number;
  fanRatio: number;
  fanRatioLaminar: number;
  bindsFraction15w: number;
  bindsFraction20w: number;
  finding: string;
  robustness: string;
  assumption: string;
  constants: { name: string; value: number; unit: string; basis: string }[];
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

export interface BandwidthMarker {
  id: "spill" | "tiered" | "peak";
  label: string;
  cxlSharePercent: number;
  ceilingGbps: number;
  meanAccessNs: number;
  limitedBy: "dimms" | "cards" | "both";
}

export interface BandwidthCurve {
  dimmGbps: number;
  cxlGbps: number;
  combinedGbps: number;
  samples: { cxlSharePercent: number; ceilingGbps: number }[];
  markers: BandwidthMarker[];
  interleaveWeights: number[];
  largestScanAtPeakGb: number;
  shapeNote: string;
  latencyNote: string;
  policyNote: string;
  scanNote: string;
  assumptionNote: string;
  sources: SourceLink[];
}

export interface MemoryResponse {
  bandwidthCurve?: BandwidthCurve | null;
  thermalSummary?: ThermalSummary | null;
  trace: MemoryState[];
  viz?: Viz | null;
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

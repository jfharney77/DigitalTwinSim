import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge XE8545 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "storage" | "cooling" | "cpu" | "dimm" | "gpu" | "fabric" | "riser" | "power";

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

export type RoomPhase =
  | "two-orders"
  | "two-ceilings"
  | "cool-hall"
  | "at-twenty-eight"
  | "past-twenty-eight"
  | "a2-edge"
  | "high-hall";

export type Status = "in-support" | "warning" | "out-of-support";

export interface BuildRequest {
  gpu: string;
  cpu: string;
  inletC: number;
  altitudeM: number;
}

export interface Verdict {
  build: BuildRequest;
  gpuLabel: string;
  gpuMemoryGb: number;
  gpuWatts: number;
  cpuLabel: string;
  cpuCores: number;
  cpuWatts: number;
  systemWatts: number;
  exceedsOnePsu: boolean;
  ceilingC: number;
  seaLevelCeilingC: number;
  ceilingSetBy: string;
  ceilingTable: string;
  ceilingNote: string;
  slopeAssumed: boolean;
  warningC: number;
  inSupport: boolean;
  warningLogged: boolean;
  gpusMayLowerPower: boolean;
  status: Status;
  marginC: number;
  otherGpu: string;
  otherCeilingC: number;
  otherMemoryGb: number;
}

export interface RoomState {
  step: number;
  phase: RoomPhase;
  label: string;
  description: string;
  activeRegions: string[];
  inletC: number;
  altitudeM: number;
  forty: Verdict;
  eighty: Verdict;
  ceiling40C: number;
  ceiling80C: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface RoomResponse {
  trace: RoomState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export interface Option {
  id: string;
  label: string;
}

export interface Options {
  gpus: Option[];
  cpus: Option[];
  inletMinC: number;
  inletMaxC: number;
  altitudeMaxM: number;
  default: BuildRequest;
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
  build: BuildRequest | null;
}

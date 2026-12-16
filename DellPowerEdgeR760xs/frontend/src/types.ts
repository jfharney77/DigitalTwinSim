import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R760xs visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "storage" | "cooling" | "cpu" | "dimm" | "riser" | "boot" | "power";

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
  | "big-disks"
  | "cage-swapped"
  | "gpu-sets-it"
  | "nothing-binds"
  | "boot-card"
  | "gpu-refused";

export interface BuildRequest {
  cpu: string;
  dimm: string;
  config: string;
  boss: boolean;
  gpus: number;
  psus: number;
}

export interface PartCell {
  id: string;
  label: string;
  power: string;
  maxC: number | null;
  limiting: boolean;
  source: string;
}

export interface Change {
  label: string;
  build: BuildRequest;
  limitC: number | null;
  cageSwap: boolean;
  baysBefore: number;
  baysAfter: number;
  losesThreeFive: boolean;
  cost: string;
}

export interface RoomVerdict {
  build: BuildRequest;
  limitC: number | null;
  ashraeClass: string;
  cells: PartCell[];
  limiting: string[];
  everyPartTies: boolean;
  classBinds: boolean;
  exclusions: string[];
  refusedBy: string;
  fanZone1: string;
  fans26: string;
  fanCapPct: number;
  heatSink: string;
  changes: Change[];
  bestChange: string;
  bestChangeC: number | null;
  bestChangeCost: string;
  drivesOnlyFixC: number | null;
}

export interface RoomState {
  step: number;
  phase: RoomPhase;
  label: string;
  description: string;
  activeRegions: string[];
  verdict: RoomVerdict;
  limitC: number;
  bestChangeC: number;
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
  cpus: Option[];
  dimms: Option[];
  configs: Option[];
  gpus: number[];
  psus: number[];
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

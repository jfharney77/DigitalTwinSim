import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE9780 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "nvswitch"
  | "supernic"
  | "fabricport"
  | "compute"
  | "slot"
  | "storage"
  | "airflow"
  | "power"
  | "management";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface NodeRegion {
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

export interface BoardLink {
  id: string;
  // "nvlink": GPU to the NVLink switches. "fabric": GPU to its SuperNIC, or
  // a SuperNIC to its OSFP cage.
  kind: "nvlink" | "fabric";
  a: string;
  b: string;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface NodeAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: NodeRegion[];
  // The HGX baseboard's wiring, as data.
  links: BoardLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  // The port-down scenario's own phases (it starts at "ready").
  | "link-lost"
  | "aborted"
  | "rerouted"
  | "resplit"
  | "repaired"
  | "off"
  | "standby"
  | "post"
  | "airflow"
  | "gpuinit"
  | "nvlink"
  | "ports"
  | "ready";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanWatts: number;
  fanPercent: number;
  hbmGbOnline: number;
  gpusInDomain: number;
  gpuFabricPortsUp: number;
  pcieSlotsUsedForGpuNetworking: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only on the steps of a failure scenario.
  deadRegions?: string[];
  detourPaths?: string[][];
  sharesOnBusiestPort?: number | null;
  crossTimeFactor?: number | null;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
}

export interface RepairRow {
  id: string;
  part: string;
  where: string;
  work: string;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
  // Only on a failure scenario.
  repairs?: RepairRow[];
  sources?: SourceLink[];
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

// One dead SuperNIC: the decision read-out (DCI-344, backend/app/nicfault.py).
export interface NicFaultRequest {
  phi: number;
  overlap: boolean;
  split: "fixed" | "even";
  windowH: number;
  restartH: number;
  trayH: number;
  abortH: number;
  spare: boolean;
}

export type NicFaultChoiceId = "degrade" | "spare" | "tray";

export interface NicFaultChoice {
  id: NicFaultChoiceId;
  costH: number;
  available: boolean;
}

export interface NicFaultAnswer {
  phi: number;
  overlap: boolean;
  split: string;
  sharesOnBusiestPort: number;
  slowdown: number;
  lossRate: number;
  noLossCeiling: number | null;
  choices: NicFaultChoice[];
  best: NicFaultChoiceId;
  breakEvenSpareH: number | null;
  breakEvenTrayH: number | null;
}

export interface NicFaultWorkedRow {
  phi: number;
  lossRate: number;
  breakEvenSpareH: number | null;
  breakEvenTrayH: number | null;
}

export interface NicFaultTable {
  defaults: NicFaultRequest;
  rows: NicFaultWorkedRow[];
  reroutes: { deadGpu: string; neighbour: string; path: string[]; port: string }[];
  notes: string[];
  sources: SourceLink[];
}

import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE9785L visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "compute"
  | "network"
  | "storage"
  | "coolant"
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

export interface MeshLink {
  id: string;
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
  // The switchless Infinity Fabric mesh, as data: one link per GPU pair.
  links: MeshLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "coolant"
  | "power"
  | "post"
  | "gpuinit"
  | "mesh"
  | "fabric"
  | "ready";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  coolantLpm: number;
  hbmGbOnline: number;
  linksTrained: number;
  switchHops: number;
  pairGbps: number;
  gpuFabricGbps: number;
  nicsUp: number;
  elapsedSeconds: number;
  cycleCost: number;
}

// What one traffic pattern puts on one link.
export interface LinkUse {
  linkId: string;
  forward: boolean; // a -> b carries traffic
  backward: boolean; // b -> a carries traffic
}

export interface TrafficPattern {
  id: "pair" | "ring" | "three-rings" | "seven-rings";
  label: string;
  linksUsed: number;
  arcsUsed: number;
  gpuEgressShare: number;
  gpuEgressGbps: number;
  uses: LinkUse[];
}

// One job's share of a node split between several, and the whole split.
export interface TenantJob {
  gpus: string[];
  size: number;
  linksPerGpu: number;
  gpuGbps: number; // both directions added
  share: number;
  switchedShare: number;
}

export interface TenantSplit {
  id: string;
  label: string;
  jobs: TenantJob[];
  linksOwned: number;
  linksIdle: number;
  caption: string;
}

export interface PowerOnResponse {
  patterns: TrafficPattern[];
  tenantSplits: TenantSplit[];
  tenantAssumption: string;
  switchedGbps: number;
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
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

// One mixture-of-experts all-to-all (DCI-270). Times are estimates; the
// switch is a hypothetical one with the same bandwidth per GPU.
export interface AllToAllCase {
  skew: number;
  megabytes: number[][];
  meshMs: number;
  switchMs: number;
  ratio: number;
}

export interface AllToAllPattern {
  id: string;
  label: string;
  explanation: string;
  cases: AllToAllCase[];
}

export interface AllToAllResponse {
  linkGbpsEachWay: number;
  gpuGbpsEachWay: number;
  gigabytesPerGpu: number;
  patterns: AllToAllPattern[];
  assumption: string;
}

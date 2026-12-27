import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Omniverse / OpenUSD composition twin. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "runtime"
  | "tool"
  | "rootlayer"
  | "sublayer"
  | "asset"
  | "resolver"
  | "stage"
  | "storage";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StageRegion {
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

export interface StageAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StageRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ComposePhase =
  | "empty"
  | "asset"
  | "root"
  | "reference"
  | "simulate"
  | "override"
  | "resolve"
  | "mute"
  | "update"
  // The broken-reference failure scenario's own steps.
  | "composed"
  | "missing"
  | "reads"
  | "restored"
  // The variants-and-payloads scenario's own steps.
  | "stock"
  | "select"
  | "unmask"
  | "variant"
  | "unload"
  | "deselect"
  // The flattened-handoff scenario's own step.
  | "flatten"
  // The inherits-and-specializes scenario's own steps.
  | "one-robot"
  | "second-robot"
  | "class"
  | "safety"
  | "mute-safety"
  | "default"
  | "strip";

export type ArcKind =
  | "local"
  | "inherit"
  | "variant"
  | "reference"
  | "payload"
  | "specialize";

export interface Opinion {
  layer: string;
  arc: ArcKind;
  value: number;
  wins: boolean;
}

// An opinion with the prim path it is authored at in its own file.
export interface SitedOpinion extends Opinion {
  path: string;
}

// One robot's two watched values on the inherits-and-specializes trace.
export interface RobotReading {
  prim: string;
  name: string;
  maxSpeed: number | null;
  speedLayer: string | null;
  speedArc: ArcKind | null;
  speedOpinions: SitedOpinion[];
  gripForce: number | null;
  gripLayer: string | null;
  gripArc: ArcKind | null;
  gripOpinions: SitedOpinion[];
}

export interface LayerFile {
  layer: string;
  file: string;
  owner: string;
  digest: string;
  changed: boolean;
  onStage: boolean;
  muted: boolean;
}

export interface ComposeState {
  step: number;
  phase: ComposePhase;
  label: string;
  description: string;
  activeRegions: string[];
  layersOnDisk: string[];
  layersOnStage: string[];
  layersMuted: string[];
  files: LayerFile[];
  composedMaxSpeed: number | null;
  winningLayer: string | null;
  opinions: Opinion[];
  composedMassKg: number | null;
  opinionsAuthored: number;
  valuesResolved: number;
  opinionsShadowed: number;
  opinionsIgnored: number;
  opinionsConsidered: number;
  sourceLayersModifiedByOthers: number;
  editsByOwner: number;
  fileConversions: number;
  exportsToUsd: number;
  elapsedMinutes: number;
  cycleCost: number;
  // Only on the broken-reference failure trace.
  unresolvedReferences?: number;
  missingFiles?: string[];
  primsOnStage?: number;
  // Only on the variants-and-payloads trace.
  variantSets?: VariantSetState[];
  payloadFile?: string;
  payloadLoaded?: boolean;
  payloadPrims?: string[];
  opinionsUnselected?: number;
  opinionsUnloaded?: number;
  // Only on the flattened-handoff trace: the flat file's own readings.
  flatFile?: string | null;
  flatMaxSpeed?: number | null;
  flatMassKg?: number | null;
  flatValuesKept?: number;
  opinionsDiscarded?: number;
  // Only on the inherits-and-specializes trace.
  robots?: RobotReading[];
  robotsChanged?: number;
  classPath?: string;
  classInherited?: boolean;
  classRule?: number | null;
  classRuleLayer?: string | null;
  classRuleMuted?: boolean;
  classRuleReaches?: number;
  classRuleWinsOn?: number;
  defaultPath?: string;
  defaultSpecialized?: boolean;
  defaultValue?: number | null;
  defaultReaches?: number;
  defaultWinsOn?: number;
  opinionsWinning?: number;
}

export interface VariantSetState {
  name: string;
  options: string[];
  selection: string | null;
  selectedBy: string | null;
}

export interface ComposeResponse {
  trace: ComposeState[];
  viz?: Viz | null;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
}

// One trace this twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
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

import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Vera Rubin NVL72 compute-tray visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "midplane"
  | "compute"
  | "network"
  | "dpu"
  | "power"
  | "liquid"
  | "rackpower"
  | "rackspine"
  | "rackcoolant"
  | "fabric";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface TrayRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // True for everything inside the tray's sheet metal; the outline is
  // derived from it.
  inTray: boolean;
  photo: Photo | null;
  // Optional depth for the isometric view, in map units.
  z?: number | null;
  height?: number | null;
}

export type Medium = "power" | "data" | "management" | "coolant";

export interface Connection {
  id: string;
  source: string;
  target: string;
  carrier: "electrical" | "fluid";
  media: Medium[];
  // internal: a module to the manifold and midplane assembly. edge: tray to rack.
  scope: "internal" | "edge";
  // How the Vera Rubin (midplane) design makes the join.
  join: "blindmate" | "cable" | "hose";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface TrayAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: TrayRegion[];
  connections: Connection[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type AssemblePhase =
  | "kit"
  | "midplane"
  | "compute"
  | "frontbays"
  | "test"
  | "insert"
  | "fabric"
  | "run"
  | "fault"
  | "service"
  | "returned"
  // The module-not-seated failure scenario's own steps.
  | "check-fails"
  | "held"
  | "reseat"
  | "retest"
  // The midplane-fault scenario's own steps.
  | "drain"
  | "remove"
  | "strip"
  | "swap-assembly"
  | "repopulate"
  | "return";

// One internal join as the cabled counterfactual would make it.
export interface Ghost {
  connection: string;
  kind: "cable" | "hose";
  count: number;
}

export interface AssembleState {
  step: number;
  phase: AssemblePhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Ids of every connection mated right now, from the engine's ledger.
  matedConnections: string[];
  partsSeated: number;
  internalMates: number;
  matesMadeTotal: number;
  // Exists to be zero: counted from the ledger, not written down.
  internalCablesInTray: number;
  internalHosesInTray: number;
  // The same seated modules under the cabled design.
  cfInternalCables: number;
  cfInternalHoses: number;
  edgeMates: number;
  faceplateCables: number;
  assemblySeconds: number;
  cfAssemblySeconds: number;
  serviceSeconds: number;
  cfServiceSeconds: number;
  matesDisturbed: number;
  cfCablesDisturbed: number;
  cfHosesDisturbed?: number;
  // DCI-111: the counterfactual as drawable data. Strand counts sum to
  // cfInternalCables / cfInternalHoses (and, for the disturbed list, to
  // cfCablesDisturbed / cfHosesDisturbed) on every step.
  cfGhosts?: Ghost[];
  cfGhostsDisturbed?: Ghost[];
  // Internal connection ids mated since the last whole-tray test.
  unverifiedMates?: string[];
  // DCI-254: cycles on the most-used internal connector, and its rating.
  cyclesUsedMax?: number;
  cyclesRated?: number;
  trayTested: boolean;
  trayInRack: boolean;
  trayServing: boolean;
  elapsedSeconds: number;
  cycleCost: number;
  // Only on the module-not-seated failure trace: what the mate check found.
  matesExpected?: number;
  matesVerified?: number;
  modulesExpected?: number;
  modulesDetected?: number;
  modulesNotSeated?: string[];
  mateCheck?: "not-run" | "failed" | "passed";
  mainPowerApplied?: boolean;
  checksRun?: number;
}

export interface Arithmetic {
  seatSeconds: number;
  cableSeconds: number;
  hoseSeconds: number;
  parts: number;
  internalMates: number;
  cfCables: number;
  cfHoses: number;
  assemblySeconds: number;
  cfAssemblySeconds: number;
}

export interface AssembleResponse {
  trace: AssembleState[];
  viz?: Viz | null;
  arithmetic: Arithmetic | null;
  // Leveled landing prose for the Assembly page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  // Present only on the midplane-fault scenario's response.
  comparison?: FaultRow[];
  comparisonNote?: string;
  // Present only on the default trace's response (DCI-254).
  wear?: WearBudget | null;
}

export interface WearBudget {
  ratings: {
    id: "io" | "liquid" | "edge";
    label: string;
    cycles: number;
    basis: "source" | "estimate";
    note: string;
    source: SourceLink | null;
  }[];
  cyclesRated: number;
  factoryCycles: number;
  replacementsPerYear: number;
  rows: {
    id: string;
    label: string;
    reseatsPerYear: number;
    cyclesPerYear: number;
    yearsToBudget: number;
    inTable: boolean;
  }[];
  note: string;
}

// One cell of the midplane-fault comparison: one fault, one design.
export interface FaultRow {
  fault: "bay-module" | "assembly";
  design: "midplane" | "cabled";
  faultLabel: string;
  designLabel: string;
  handsOnSeconds: number;
  joinsDisturbed: number;
  joinsText: string;
  liquidJoinsOpened: number;
  spare: string;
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

// Spare trays in the NVLink domain (DCI-263, GET /api/spares).
export interface SpareRow {
  traysUsed: number;
  spares: number;
  canRun: number;
  tauHours: number;
  waste: number;
  goodput: number;
}

export interface SpareCase {
  rateId: string;
  failPerDay: number;
  repairHours: number;
  crews: number;
  rows: SpareRow[];
  bestTraysUsed: number;
  downShares: number[];
}

export interface SpareCrossover {
  rateId: string;
  crews: number;
  fromTrays: number;
  toTrays: number;
  repairHours: number | null;
  ruleOfThumbHours: number;
}

export interface SparesResponse {
  trays: number;
  gpusPerTray: number;
  title: string;
  intro: string;
  inputs: {
    id: string;
    label: string;
    value: number;
    unit: string;
    basis: "source" | "derived" | "estimate";
    note: string;
    source: SourceLink | null;
  }[];
  rates: { id: string; label: string; multiplier: number; failPerDay: number; mtbfDays: number }[];
  repairs: { hours: number; label: string }[];
  crewChoices: number[];
  defaultRateId: string;
  defaultRepairHours: number;
  defaultCrews: number;
  cases: SpareCase[];
  crossovers: SpareCrossover[];
  custom: SpareCase | null;
  question: { prompt: string; answer: string };
  note: string;
  limits: string[];
}

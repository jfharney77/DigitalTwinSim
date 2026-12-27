import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PERC H975i visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "host"
  | "management"
  | "power"
  | "link"
  | "roc"
  | "cache"
  | "flash"
  | "energy"
  | "backplane"
  | "drive";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ControllerRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which part of the picture the region is in: "server", "link",
  // "controller" or "drives". The renderer outlines the controller from it.
  zone: string;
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

export interface ControllerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ControllerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type WritePhase =
  | "charge"
  | "armed"
  | "write"
  | "ack"
  | "parity"
  | "cut"
  | "save"
  | "dark"
  | "restore"
  | "flush"
  | "consistent"
  // Failure scenarios only (backend/app/scenarios.py).
  | "deadcard"
  | "replace"
  | "import"
  | "check";

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  writesOnDrives: number;
  acknowledgedWritesLost: number;
}

export type CachePolicy = "write-through" | "write-back" | "off";
export type ControllerSource = "server" | "pack" | "none";

export interface WriteState {
  step: number;
  phase: WritePhase;
  label: string;
  description: string;
  activeRegions: string[];
  serverPower: boolean;
  controllerSource: ControllerSource;
  cachePolicy: CachePolicy;
  packJoules: number;
  packPercent: number;
  packArmed: boolean;
  writesPending: number;
  writesAcknowledged: number;
  writesOnDrives: number;
  writesInCache: number;
  writesInFlash: number;
  unackedWritesDropped: number;
  acknowledgedWritesLost: number;
  exposedMb: number;
  savePercent: number;
  // null on steps where nothing is acknowledged.
  ackLatencyUs: number | null;
  elapsedMs: number;
  cycleCost: number;
}

export interface PolicyOutcome {
  case: string;
  label: string;
  packJoulesAtCut: number;
  ackLatencyUs: number;
  writesAcknowledged: number;
  exposedAtCut: number;
  acknowledgedWritesLost: number;
  basis: string;
}

export interface EnergyBudget {
  cacheGb: number;
  flashWriteMbPerS: number;
  saveSeconds: number;
  saveWatts: number;
  saveJoules: number;
  packNewJoules: number;
  packAgedJoules: number;
  armThresholdJoules: number;
  marginNew: number;
  marginAged: number;
  basis: string;
}

export interface WriteResponse {
  trace: WriteState[];
  viz?: Viz | null;
  writeKib: number;
  energy: EnergyBudget;
  policies: PolicyOutcome[];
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

// --- GET /api/pack-life (backend/app/pack.py, DCI-363) ---------------------

export interface PackCell {
  id: string;
  label: string;
  c0F: number;
  esr0Mohm: number;
  vRated: number;
  cellsInSeries: number;
  vMinStack: number;
  efficiency: number;
  saveWatts: number;
  refTempC: number;
  tauEolH: number;
  tempDoublingC: number;
  voltDoublingV: number;
  fadeAtEol: number;
  esrGrowthAtEol: number;
  // Where each number comes from, keyed by the field names above.
  basis: Record<string, string>;
}

export interface PackAge {
  years: number;
  fadeFraction: number;
  capacitanceF: number;
  esrMohm: number;
  chargeVPerCell: number;
  usableJ: number;
  armJ: number;
  writeBack: boolean;
}

export interface PackLifeRow {
  policy: string;
  policyLabel: string;
  packC: number;
  guard: number;
  yearsOfWriteBack: number;
  finalChargeV: number;
  beyondHorizon: boolean;
}

export interface PackUsableRow {
  chargeVPerCell: number;
  usableJ: number;
  idealJ: number;
  writeBack: boolean;
}

export interface PackBestFixed {
  packC: number;
  guard: number;
  chargeVPerCell: number;
  years: number;
}

export interface PackGuardRow {
  guard: number;
  leastChargeNewV: number;
  yearsOfWriteBack: number;
  beatsBestFixed: boolean;
}

export interface PackTwinCheck {
  traceNewJ: number;
  modelNewJ: number;
  traceAgedFraction: number;
  modelEolFraction: number;
  traceAgedJ: number;
  packC: number;
  yearsToTraceAged: number;
}

export interface PackForecast {
  id: string;
  label: string;
  packC: number;
  measuredYears: number;
  nameplateYears: number;
  fittedYears: number;
  actualYears: number;
}

export interface PackCalibration {
  cell: PackCell;
  rows: PackLifeRow[];
  note: string;
}

export interface PackLifeResponse {
  title: string;
  intro: string;
  basis: string;
  armJ: number;
  guard: number;
  learnDays: number;
  horizonYears: number;
  // Where learnDays, guard and horizonYears come from.
  policyBasis: Record<string, string>;
  cell: PackCell;
  usableNew: PackUsableRow[];
  leastChargeNewV: number;
  rows: PackLifeRow[];
  bestFixed: PackBestFixed;
  bestFixedSameGuard: PackBestFixed;
  guardRows: PackGuardRow[];
  breakEvenGuard: number;
  trajectory: PackAge[];
  twinCheck: PackTwinCheck;
  forecasts: PackForecast[];
  alternative: PackCalibration;
  notes: string[];
}

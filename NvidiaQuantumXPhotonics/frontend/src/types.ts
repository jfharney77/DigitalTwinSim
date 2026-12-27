import type { Viz } from "@twinsim/twin-ui";
// Wire types for the co-packaged-optics switch visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cooling"
  | "power"
  | "asic"
  | "engine"
  | "fiber"
  | "ghost"
  | "faceplate"
  | "laser"
  | "farend"
  | "package";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface SwitchRegion {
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

export interface SwitchAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: SwitchRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LightPhase =
  | "dark"
  | "power"
  | "light"
  | "serdes"
  | "modulate"
  | "faceplate"
  | "link"
  | "ledger"
  | "laserswap"
  | "enginefault"
  | "steady"
  | "resiliency"
  // The laser-source-fails scenario's own phases (backend/app/scenarios.py).
  | "laserfault"
  | "located"
  | "servicecall"
  | "extract"
  | "inspect"
  | "seat"
  | "relit"
  | "restored"
  // The one-port-dark scenario's (TI-067).
  | "porterror"
  | "clean"
  | "movefibre"
  | "loopback"
  | "moduleswap"
  | "verdict"
  | "fulltraffic"
  | "trafficstop"
  | "coldsoak"
  | "burst"
  | "hotsoak"
  | "ringledger";

// DCI-238: one build's 576 rings at one moment. The model's numbers.
export interface RingSide {
  asicWatts: number;
  kelvin: number;
  rampKPerS: number;
  lagK: number;
  heaterWatts: number;
  lanesOutOfRange: number;
  lanesFaded: number;
  lanesFlipped: number;
  worstPenaltyDb: number | null;
  ringLockMarginK: number;
}

export interface LightState {
  step: number;
  phase: LightPhase;
  label: string;
  description: string;
  activeRegions: string[];
  portsUp: number;
  pluggableTransceivers: number;
  cfPluggableTransceivers: number;
  lasersLit: number;
  cfLasersLit: number;
  electricalLossDb: number;
  cfElectricalLossDb: number;
  opticsWatts: number;
  cfOpticsWatts: number;
  portsDown: number;
  cfPortsDown: number;
  repairAtFaceplate: boolean;
  elapsedSeconds: number;
  cycleCost: number;
  // Failure-scenario fields; all at their nothing-is-wrong defaults on the
  // happy path.
  failedEls: number | null;
  slotEmptyMinutes: number;
  portMinutesLost: number;
  // Drawing fields (DCI-126): the failed sub-assembly's region id, and the
  // port indices (0 to 143) the map draws dark or crossed. Which ports sit
  // behind which unit is the twin's reading.
  failedOsa: string | null;
  darkPorts: number[];
  crossedPorts: number[];
  // DCI-130: the resiliency model's result; null off its own step.
  resiliency: Resiliency | null;
  // DCI-238: only the thermal scenario's steps carry this.
  thermal?: { liquid: RingSide; air: RingSide };
}

export interface Arithmetic {
  ports: number;
  lanes: number;
  asicPackages: number;
  opticalSubAssemblies: number;
  opticalEngines: number;
  elsModules: number;
  lasers: number;
  cfModules: number;
  cfLasers: number;
  portsPerEls: number;
  portsPerSubAssembly: number;
  portsPerModule: number;
  wattsPerInterface: number;
  cfWattsPerInterface: number;
  opticsWattsSaved: number;
  electricalLossDb: number;
  cfElectricalLossDb: number;
  lossRatio: number;
  switchWatts: number;
  cfSwitchWatts: number;
  switchWattsSaved: number;
  switchWattsNotItemised: number;
}

export interface LightpathResponse {
  trace: LightState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  scenario: string;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
  intro: string;
  telemetryNote: string;
  playbackHint: string;
  phases: string[];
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

// GET /api/counterfactual: the other machine as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: SwitchAnatomy;
  litWith: Record<string, string[]>;
}

// --- the resiliency model (backend/app/availability.py, DCI-130) ---------------

// Carried by the trace's `resiliency` step. Port-hours lost per switch per
// year on estimated rates.
export interface Resiliency {
  portHoursPerYear: number;
  cfPortHoursPerYear: number;
  resiliencyRatio: number;
  portHoursPerEngineFit: number;
  engineFitForParity: number | null;
  engineFitForTenX: number | null;
}

export interface ResiliencyRate {
  id: string;
  label: string;
  unit: string;
  value: number;
  min: number;
  max: number;
  step: number;
  slider: boolean;
  basis: string;
  blurb: string;
}

export interface ResiliencyCounts {
  ports: number;
  modules: number;
  lasersPerModule: number;
  portsPerModule: number;
  lasers: number;
  elsModules: number;
  portsPerLaser: number;
  portsPerEls: number;
  engines: number;
  portsPerOsa: number;
}

export interface ResiliencyResult {
  pluggableLasers: number;
  pluggableElectronics: number;
  cpoLasers: number;
  cpoEls: number;
  cpoEngines: number;
  pluggable: number;
  cpoFaceplate: number;
  cpo: number;
  ratio: number;
  ceilingRatio: number;
  portHoursPerEngineFit: number;
  engineFitForParity: number | null;
  engineFitForTenX: number | null;
  incidentRatio: number;
}

export interface BreakEvenRow {
  moduleFit: number;
  osaDarkHours: number;
  ceilingRatio: number;
  engineFitForParity: number | null;
  engineFitForTenX: number | null;
}

export interface SourceRead {
  label: string;
  url: string;
  says: string;
  isNot: string;
}

export interface ResiliencyResponse {
  title: string;
  summary: string;
  verdict: string;
  assumptions: string[];
  rates: ResiliencyRate[];
  counts: ResiliencyCounts;
  result: ResiliencyResult;
  table: BreakEvenRow[];
  engineHoursToShowParity: number | null;
  hoursPerYear: number;
  fitHours: number;
  sources: SourceRead[];
}

// --- fault finding (backend/app/diagnosis.py, TI-067) --------------------------

export interface DiagnosisResponse {
  title: string;
  summary: string;
  table: { portsDown: number; candidates: string[]; firstAction: string; fieldRepair: string }[];
  causes: {
    id: string;
    label: string;
    verdict: string;
    partReplaced: string;
    steps: string[];
    pluggableSteps: string[];
  }[];
  notes: string[];
  sources: SourceLink[];
}

// DCI-238: GET /api/ring-lock (backend/app/ringlock.py).
export interface MechanismBar {
  id: string;
  label: string;
  unit: string;
  limit: number;
  limitLabel: string;
  liquid: number;
  air: number;
  liquidShare: number;
  airShare: number;
  basis: string;
}

export interface RingCase {
  id: string;
  label: string;
  note: string;
  linewidthPm: number;
  biasPm: number;
  flipK: number;
  flipKUnheated: number;
  reachK: number;
  stiffness: number;
  redSideLimitMw: number;
  airOutOfRange: number;
  airFaded: number;
  airFlipped: number;
  mechanisms: MechanismBar[];
  curve: { kelvin: number; heated: number | null; unheated: number | null }[];
}

export interface RingLockResponse {
  title: string;
  summary: string;
  verdict: string;
  basis: string;
  lanes: number;
  budgetWatts: number;
  liquidBandK: number;
  airBandK: number;
  liquidSinkAtReach: number;
  airSinkAtReach: number;
  worstRampKPerS: number;
  cases: RingCase[];
  powerRows: {
    busMw: number;
    flipK: number;
    toleranceCoolingK: number;
    toleranceWarmingK: number;
    airOutOfRange: number;
    airFaded: number;
    airFlipped: number;
  }[];
  sweep: {
    q: number;
    driftPmPerK: number;
    flipKUnheated: number;
    reachK: number;
    loopHzNeeded: number;
    wattsShare: number;
    liquidReachShare: number;
    airReachShare: number;
  }[];
  heaterRows: {
    label: string;
    mwPerRing: number;
    wattsAllRings: number;
    budgetShare: number;
    withinRange: boolean;
  }[];
  assumptions: string[];
  constants: {
    label: string;
    unit: string;
    value: number;
    low: number;
    high: number;
    estimated: boolean;
    source: string;
    url: string;
  }[];
  sources: { label: string; url: string; settles: string }[];
}

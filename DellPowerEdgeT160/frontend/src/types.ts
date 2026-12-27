import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the T160 branch-office-year visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "room"
  | "outlet"
  | "storage"
  | "raid"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "management"
  | "network"
  | "expansion"
  | "boot";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface TowerRegion {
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

export interface TowerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: TowerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where power travels on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type YearPhase =
  | "delivered"
  | "standby"
  | "poweron"
  | "post"
  | "idle"
  | "workday"
  | "closet"
  | "psufail"
  | "waiting"
  | "repaired"
  | "drivefail"
  | "driveswap"
  | "rebuild"
  | "yearend"
  // The power-cut scenario.
  | "working"
  | "cut"
  | "onbattery"
  | "cleanshutdown"
  | "dead"
  | "powerreturns"
  | "recovered";

export type ServerState = "off" | "standby" | "running" | "down";
export type ArrayState = "none" | "optimal" | "degraded" | "rebuilding" | "failed" | "unknown";
export type Outage = "none" | "unplanned" | "planned";

export interface OfficeState {
  step: number;
  phase: YearPhase;
  label: string;
  description: string;
  activeRegions: string[];
  serverState: ServerState;
  // Ledger 1: parts whose single failure stops the server.
  exposedSinglePoints: number;
  exposed: string[];
  // The same parts as region ids, and the part that fails on this step.
  exposedRegions: string[];
  failedRegions: string[];
  exposedOneDrive: number;
  // Ledger 2: hours of outage so far; the two parts sum to the total.
  downtimeHours: number;
  unplannedDowntimeHours: number;
  plannedDowntimeHours: number;
  outage: Outage;
  // Ledger 3: the DC load, what the wall supplies for it, and that draw
  // held for a year. wallWatts = dcWatts + conversionLossWatts.
  standbyWatts: number;
  hostWatts: number;
  peripheralWatts: number;
  dcWatts: number;
  wallWatts: number;
  conversionLossWatts: number;
  loadPercent: number;
  efficiencyPercent: number;
  // False below 20% load, where Dell publishes no efficiency figure.
  efficiencyPublished: boolean;
  kwhPerYear: number;
  // Ledger 4: the ambient class limit minus the air temperature.
  roomTempC: number;
  ambientLimitC: number;
  ambientHeadroomC: number;
  inSpec: boolean;
  drivesHealthy: number;
  arrayState: ArrayState;
  elapsedDays: number;
  elapsedHours: number;
  cycleCost: number;
}

export interface Build {
  id: string;
  name: string;
  psu: string;
  ambientClass: string;
  dataDrives: number;
  mirrored: boolean;
  boot: string;
  repair: string;
}

export interface BuildRow {
  id: string;
  name: string;
  summary: string;
  psu: string;
  ambientClass: string;
  storage: string;
  repair: string;
  exposedSinglePoints: number;
  exposed: string[];
  peakExposedSinglePoints: number;
  psuFaultDown: boolean;
  psuFaultHours: number;
  driveFaultHours: number;
  downtimeHours: number;
  unplannedDowntimeHours: number;
  plannedDowntimeHours: number;
  yearKwh: number;
  closetHeadroomC: number;
  closetInSpec: boolean;
  traced: boolean;
}

export interface PsuRow {
  id: string;
  name: string;
  efficiencyClass: string;
  ratedWatts: number;
  heatBtuPerHour: number;
  maxAmpsLowLine: number;
  maxAmpsHighLine: number;
  target20Percent: number;
  target50Percent: number;
  target100Percent: number;
  idleLoadPercent: number;
  idleWallWatts: number;
  idlePublished: boolean;
  workLoadPercent: number;
  workWallWatts: number;
  workPublished: boolean;
  yearKwh: number;
  yearKwhIsBestCase: boolean;
}

export interface AmbientRow {
  ambientClass: string;
  minC: number;
  maxC: number;
  offeredAs: string;
  restrictions: string;
  closetTempC: number;
  closetHeadroomC: number;
  closetInSpec: boolean;
}

export interface Constant {
  name: string;
  value: number;
  unit: string;
  estimated: boolean;
  source: string;
}

export interface OfficeResponse {
  trace: OfficeState[];
  // Leveled landing prose (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // The build the trace follows and the tables it is one row of.
  build: Build | null;
  builds: BuildRow[];
  supplies: PsuRow[];
  ambient: AmbientRow[];
  constants: Constant[];
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
}

export type CutOutcome = "rode-through" | "shut-down-cleanly" | "stopped-hard";
export type Restart = "last" | "on";

export interface CutSummary {
  cutMinutes: number;
  upsWh: number;
  restart: Restart;
  wallWatts: number;
  rideMinutes: number;
  outcome: CutOutcome;
  downtimeMinutes: number;
}

export interface CutRow {
  id: string;
  name: string;
  upsWh: number;
  shortOutcome: CutOutcome;
  shortDowntimeHours: number;
  longOutcome: CutOutcome;
  longDowntimeHours: number;
}

// GET /api/office?scenario=power-cut
export interface CutResponse extends OfficeResponse {
  scenario: string;
  cut: CutSummary;
  cutRows: CutRow[];
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  cutMinutesChoices: number[];
  upsWhChoices: number[];
  restartChoices: Restart[];
}

// The reader's choice. The defaults are the backend's.
export interface CutChoice {
  cut: number;
  ups: number;
  restart: Restart;
}

export const DEFAULT_CUT: CutChoice = { cut: 240, ups: 0, restart: "last" };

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

// DCI-369: the fitted loss curve below 20% load (GET /api/losscurve).
export interface LossResidual {
  loadPercent: number;
  dcWatts: number;
  publishedPercent: number;
  fittedPercent: number;
  gapPoints: number;
}

export interface LossLoad {
  id: string;
  name: string;
  dcWatts: number;
  loadPercent: number;
  published: boolean;
  holdEfficiencyPercent: number;
  holdWallWatts: number;
  fittedEfficiencyPercent: number;
  fittedWallWatts: number;
}

export interface LossCurveRow {
  id: string;
  name: string;
  efficiencyClass: string;
  ratedWatts: number;
  fixedWatts: number;
  proportionalPercent: number;
  squarePerKilowatt: number;
  exact: boolean;
  heldAtZero: string[];
  peakEfficiencyWatts: number;
  residuals: LossResidual[];
  loads: LossLoad[];
  yearKwhHold: number;
  yearKwhFitted: number;
  yearKwhHoldUnrounded: number;
  yearKwhFittedUnrounded: number;
}

export interface LossCurveResponse {
  introTitle: string;
  intro: string;
  supplies: LossCurveRow[];
  savingKwhHold: number;
  savingKwhFitted: number;
  savingKwhHoldUnrounded: number;
  savingKwhFittedUnrounded: number;
  worstGapPoints: number;
  notes: string[];
  constants: Constant[];
}

// DCI-368: the odds behind the scripted year (GET /api/odds).
export interface OddsWait {
  id: string;
  name: string;
  meanHours: number;
  medianHours: number;
  minHours: number;
  maxHours: number;
  shareOverScriptedPercent: number;
  shareOverTwoDaysPercent: number;
  shareOverADayPercent: number;
}

export interface OddsWeekHour {
  hour: number;
  day: string;
  hourOfDay: number;
  nbdWaitHours: number;
  onSiteWaitHours: number;
}

export interface OddsPartRow {
  part: string;
  failuresPerYearPercent: number;
  temperatureFactor: number;
  meanOutageHours: number;
  shareLongPercent: number;
  expectedHours: number;
}

export interface OddsBuildRow {
  id: string;
  name: string;
  repair: string;
  singlePoints: string[];
  eventsPerYear: number;
  expectedUnplannedHours: number;
  expectedPlannedHours: number;
  longOutageOneYearPercent: number;
  longOutageFiveYearPercent: number;
  twoOrMoreEventsPercent: number;
  scriptedUnplannedHours: number;
  traced: boolean;
  rank: number;
}

export interface OddsUreRow {
  capacityTb: number;
  driveClass: string;
  unreadablePercent: number;
  perYearPercent: number;
}

export interface OddsMirror {
  windowHours: number;
  firstFailuresPerYearPercent: number;
  secondFailurePerMillion: number;
  secondFailurePerYearPerMillion: number;
  defaultCapacityTb: number;
  unreadable: OddsUreRow[];
  note: string;
}

export interface OddsResponse {
  introTitle: string;
  intro: string;
  longOutageHours: number;
  scriptedWaitHours: number;
  scriptNote: string;
  rankNote: string;
  waits: OddsWait[];
  week: OddsWeekHour[];
  parts: OddsPartRow[];
  builds: OddsBuildRow[];
  mirror: OddsMirror;
  constants: Constant[];
}

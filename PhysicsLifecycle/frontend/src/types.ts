// Wire types for the telecom & sustainability simulator.

export type Product = "telecomblocks" | "circulardesign";
export type DeployMode = "diy" | "blocks";
export type Grid = "clean" | "average" | "coal";
// Which hand-off branch the animation draws.
export type SecondLifeOutcome = "likely" | "yes" | "no";

export interface LifecycleConfig {
  product: Product;
  sites: number;
  deployMode: DeployMode;
  extendedTemp: boolean;
  spareCapacity: boolean;
  remoteRemediation: boolean;
  subscribersPerSiteK: number;
  batteryReplaceable: boolean;
  ramSocketed: boolean;
  chassisRecycled: boolean;
  portsModular: boolean;
  grid: Grid;
  firstOwnerYears: number;
  annualKwh: number;
  secondLifeOutcome?: SecondLifeOutcome;
}

export type EventAction = "deploy-sites" | "heatwave" | "bundle-update";

export interface SimEvent {
  atD: number;
  action: EventAction;
  value?: number | null;
}

export interface Scenario {
  config: LifecycleConfig;
  durationD: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  tD: number;
  sitesTotal: number;
  sitesUp: number;
  coveragePct: number;
  subscribersServedK: number;
  integrationHoursCum: number;
  mismatchEventsCum: number;
  availabilityPct: number;
  ambientC: number;
  updating: boolean;
  embodiedKgCum: number;
  useKgCum: number;
  totalCarbonKg: number;
  usefulYears: number;
  carbonPerUsefulYear: number;
  devicesConsumed: number;
  ewasteKg: number;
  tcoUsd: number;
  deviceAlive: boolean;
  onSecondLife: boolean;
  disassemblyMinutes: number;
  regionLoad: Record<string, number>;
}

export interface LogEntry {
  tD: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  integrationHours: number;
  mismatchEvents: number;
  availabilityPct: number;
  minCoveragePct: number;
  totalCarbonKg: number;
  carbonPerUsefulYear: number;
  devicesConsumed: number;
  ewasteKg: number;
  tcoUsd: number;
  gotSecondLife: boolean;
  // DCI-055, circular design only: null and [] for telecom.
  breakevenSaving?: number | null;
  refreshCurve?: RefreshPoint[];
  replacement?: Replacement | null;
  // TI-048: the expectation over the two hand-off branches.
  expectedCarbonPerUsefulYear?: number | null;
  expectedUsefulYears?: number | null;
  secondLife?: SecondLife | null;
}

export interface LifeBranch {
  totalCarbonKg: number;
  usefulYears: number;
  carbonPerUsefulYear: number;
  aliveDays: number;
}

export interface SecondLife {
  odds: number;
  path: "yes" | "no";
  handoffReached: boolean;
  refurbished: LifeBranch;
  recycled: LifeBranch;
  expectedTotalCarbonKg: number;
}

export interface RefreshPoint {
  years: number;
  kg: number;
  devices: number;
}

// Keep or replace, in carbon only. Mirrors backend/app/models.py.
export interface Replacement {
  embodiedKg: number;
  useKgPerYear: number;
  paybackYears: number;
  maxSavingKg: number;
  breakevenSaving: number;
  canPayBack: boolean;
  embodiedLowKg: number;
  embodiedHighKg: number;
  breakevenSavingLow: number;
  breakevenSavingHigh: number;
  verdictRestsOnEstimate: boolean;
  secondLifeOdds: number;
  displacedKg: number;
  breakevenSavingDisplaced: number;
  canPayBackDisplaced: boolean;
  efficiencyGainPerYear: number;
  efficiencyGainEstimated: boolean;
  horizonYears: number;
  bestRefreshYears: number;
  bestRefreshKg: number;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "coverage" | "site" | "integration" | "environment" | "device"
  | "battery" | "materials" | "grid" | "ledger" | "secondlife";

export interface MapRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface LifecycleMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MapRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  // The canonical foil to run beside this preset (A/B compare).
  comparePresetId?: string | null;
  config: LifecycleConfig;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

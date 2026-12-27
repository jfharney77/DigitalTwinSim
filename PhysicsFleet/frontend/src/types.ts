// Wire types for the fleet-operations simulator.

export type Product =
  | "vxrail" | "privatecloud" | "apex" | "nativeedge" | "automationstudio";
export type OpsMode = "manual" | "automated";
export type DemandCurve = "steady" | "seasonal" | "spiky";
export type SiteClass = "factory" | "store" | "clinic";

export interface FleetConfig {
  product: Product;
  sites: number;
  nodesPerSite: number;
  opsMode: OpsMode;
  ftt: number;
  stacks: number;
  catalog: boolean;
  committedVms: number;
  bufferPct: number;
  demandCurve: DemandCurve;
  siteClass: SiteClass;
  twoNodeHa: boolean;
  wanReliable: boolean;
  testGate: boolean;
  // DCI-083: absent on the wire while it holds the default (all at once).
  rollout?: RolloutPolicy;
}

export type RolloutMode = "all-at-once" | "constant-rate" | "stages" | "optimal";

export interface RolloutPolicy {
  mode: RolloutMode;
  stages: { nodes: number; soakD: number }[];
  stopOnSymptom: boolean;
  detectionDelayD: number;
  durationD: number | null;
  stageCount: number;
  respectPatchBudget: boolean;
}

export const DEFAULT_ROLLOUT: RolloutPolicy = {
  mode: "all-at-once", stages: [], stopOnSymptom: true, detectionDelayD: 0,
  durationD: null, stageCount: 5, respectPatchBudget: true,
};

export interface Workload {
  vmsPerSite: number;
  growthPctMonth: number;
  vmSizeCapacity: number;
}

export type EventAction =
  | "deploy-sites"
  | "node-fault"
  | "cluster-update"
  | "bad-change"
  | "wan-outage"
  | "demand-spike";

export interface SimEvent {
  atD: number;
  action: EventAction;
  value?: number | null;
}

export interface Scenario {
  config: FleetConfig;
  workload: Workload;
  durationD: number;
  events: SimEvent[];
  // DCI-083: a bad release's symptom law (illustrative); absent = default.
  release?: { pBad: number; hazardPerNodeDay: number; hazardShape: number | null };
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
  adminHoursToday: number;
  adminHoursCum: number;
  adminHoursPerMonth: number;
  sitesDeployed: number;
  nodesTotal: number;
  nodesHealthy: number;
  vmsRunning: number;
  vmsDemand: number;
  capacityVms: number;
  headroomPct: number;
  exposure: boolean;
  exposureDaysCum: number;
  /** Sites exposed today; present only for more than one site. */
  exposedSites?: number;
  workloadsDeployed: number;
  deployHoursCum: number;
  versionCurrentPct: number;
  driftCount: number;
  outageMinutesCum: number;
  availabilityPct: number;
  truckRolls: number;
  faultsCum: number;
  updating: boolean;
  monthlyBill: number;
  commitmentUtilizationPct: number;
  costPerVmHourAsvc: number;
  costPerVmHourCapex: number;
  regionLoad: Record<string, number>;
  // DCI-083, staged rollouts of a bad release only.
  rolloutNodesOnRelease?: number;
  rolloutExposureNodeDays?: number;
  rolloutPosteriorBadPct?: number;
}

export interface LogEntry {
  tD: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  adminHoursTotal: number;
  availabilityPct: number;
  outageMinutes: number;
  truckRolls: number;
  faults: number;
  exposureDays: number;
  workloadsDeployed: number;
  deployHours: number;
  finalVersionCurrentPct: number;
  totalBill: number;
  meanCostPerVmHourAsvc: number;
  meanCostPerVmHourCapex: number;
  blastRadiusNodes?: number;
  blastRadiusExpected?: number;
}

export interface RolloutReport {
  planPath: [number, number][];
  optimumPath: [number, number][];
  durationD: number;
  patchWindowD: number;
  stopD: number | null;
  planBlastExpected: number;
  optimumBlast: number;
  constantRateBlast: number;
  medianExposureNodeDays: number;
  budgetBound: boolean;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  rollout?: RolloutReport;
}

export type RegionKind =
  | "controlplane" | "site" | "node" | "workload" | "ops" | "economics"
  | "pipeline" | "catalog" | "wan";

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

export interface FleetMap {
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
  config: FleetConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface ScenarioVariant {
  label: string;
  config: FleetConfig;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
  variants: ScenarioVariant[];
}

export interface GlossaryTerm {
  term: string;
  gloss: string;
}

export interface Intro {
  body: string;
  glossary: GlossaryTerm[];
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

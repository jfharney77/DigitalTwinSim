// Wire types for the rack PDU & UPS simulator. These mirror the pydantic
// models in backend/app/models.py (snake_case → camelCase).

export type Phase = "A" | "B" | "C";
export type Feed = "A" | "B"; // the two PDUs, not the phases
export type Chemistry = "vrla" | "lithium";

export const BREAKER_AMP_TIERS = [16, 20, 30, 32];
export const UPS_WH_TIERS = [500, 1000, 2000];
export const LOAD_SLOTS = 8;

export interface RackLoad {
  label: string;
  powerW: number;
  phase: Phase;
  // TI-046, read only with secondFeed. Absent means 2 cords / PDU A.
  cords?: 1 | 2;
  feed?: Feed;
  // DCI-300. Absent: the load reappears at its steady watts after an outage.
  powerOn?: PowerOnProfile | null;
  onDelayS?: number;
}

export interface PowerOnProfile {
  inrushPeakA: number; // per supply (Dell's manual figure)
  inrushMs: number;
  bootMultiplier: number; // estimate
  bootS: number; // estimate
}

export type RestartPlan = "all-at-once" | "staggered";
export const INRUSH_PEAK_TIERS = [20, 25, 30, 50, 55];
export const DEFAULT_POWER_ON: PowerOnProfile = {
  inrushPeakA: 25,
  inrushMs: 10,
  bootMultiplier: 1.3,
  bootS: 90,
};

export interface RestartOutlet {
  slot: number;
  label: string;
  phase: Phase;
  role: string;
  delayS: number;
  inrushPeakA: number;
}

export interface RestartBreaker {
  feed: Feed;
  phase: Phase;
  supplies: number;
  perWindow: number;
  worstGroup: number;
  worstPeakA: number;
  restoreS: number;
  tripped: boolean;
}

export interface Restart {
  plan: RestartPlan;
  magneticAmps: number;
  margin: number;
  gapS: number;
  bootTripMultiple?: number | null;
  outlets: RestartOutlet[];
  breakers: RestartBreaker[];
  restoreS: number;
  restoredAtS?: number | null;
  trippedOnRestore: Phase[];
}

export interface RackConfig {
  loads: RackLoad[];
  breakerAmps: number;
  upsChemistry: Chemistry;
  upsNameplateWh: number;
  upsAgeYears: number;
  startChargePct: number;
  // Opt-in physics (DCI-088, DCI-093, DCI-113); absent means the default.
  harmonics?: "off" | "pf-consistent" | "class-d-limit";
  batteryModel?: "linear" | "kibam";
  breakerModel?: "i2t" | "thermal";
  breakerPreloadPct?: number | null;
  generator?: Record<string, number> | null;
  secondFeed?: boolean; // TI-046: PDU B beside PDU A; the UPS backs A only
  // DCI-389: a breaker upstream of the PDU and the fault loop (estimates).
  feedBreaker?: FeedBreaker | null;
  branchCurve?: BreakerCurve;
  sourceOhm?: number;
  whipLengthM?: number;
  whipMm2?: number;
  restartPlan?: RestartPlan; // DCI-300
}

export interface Environment {
  roomTempC: number;
}

export type EventAction =
  | "utility-fail"
  | "utility-restore"
  | "move-load"
  | "set-load"
  | "self-test"
  | "fail-feed"
  | "restore-feed"
  | "short"; // DCI-389: index is the slot whose cord shorts

export interface SimEvent {
  atS: number;
  action: EventAction;
  index?: number | null;
  value?: number | null;
  phase?: Phase | null;
  feed?: Feed | null;
}

export interface Scenario {
  config: RackConfig;
  environment: Environment;
  durationS: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

// TI-046: one PDU's three breakers on one tick.
export interface FeedState {
  energised: boolean;
  inputW: number;
  phaseW: Record<Phase, number>;
  phaseAmps: Record<Phase, number>;
  phasePct: Record<Phase, number>;
  trippedPhases: Phase[];
  neutralAmps: number;
  failoverPct: Record<Phase, number>; // if the other PDU died now
}

export interface SimState {
  t: number;
  utilityOn: boolean;
  onBattery: boolean;
  rackPowered: boolean;
  phaseAW: number;
  phaseBW: number;
  phaseCW: number;
  phaseAAmps: number;
  phaseBAmps: number;
  phaseCAmps: number;
  phaseAPct: number;
  phaseBPct: number;
  phaseCPct: number;
  trippedPhases: Phase[];
  imbalancePct: number;
  // Fundamental current in the shared neutral. Optional: a response from
  // before the field existed has none, and the meters then draw no rose.
  neutralAmps?: number;
  pduInputW: number;
  acInputW: number;
  batteryOutputW: number;
  inverterLossW: number;
  chargeDrawW: number;
  chargePct: number;
  batteryWhRemaining: number;
  predictedRuntimeMin: number;
  actualRuntimeMin: number;
  selfTested: boolean;
  regionWatts: Record<string, number>;
  // Opt-in physics: present only when the scenario turns it on.
  // DCI-088 harmonics.
  neutralRmsAmps?: number;
  neutralTriplenAmps?: number;
  thdPct?: number;
  kFactor?: number;
  // DCI-093 kinetic battery and generator.
  cellVoltage?: number;
  batteryCurrentA?: number;
  availableChargePct?: number;
  boundChargePct?: number;
  maxPowerW?: number;
  generatorState?: string;
  // DCI-113 thermal breaker, per phase.
  breakerTheta?: Record<Phase, number>;
  tripEtaS?: Record<Phase, number | null>;
  meanAmps60s?: Record<Phase, number>;
  rmsAmps60s?: Record<Phase, number>;
  // TI-046: present only with two PDUs.
  feeds?: Record<Feed, FeedState>;
  // DCI-389: present once a cord has shorted; feedOpen with a feed breaker.
  faultAmps?: number;
  faultSlot?: number;
  branchTrip?: TripLevel;
  feedTrip?: TripLevel;
  selective?: boolean;
  feedOpen?: Feed[];
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakInputW: number;
  worstImbalancePct: number;
  batteryCapacityFraction: number;
  predictedRuntimeMinAtFailure: number;
  actualRuntimeMinSurvived: number;
  trippedPhases: Phase[];
  rackWentDark: boolean;
  darkReason: string;
  runtimeLinearMin?: number;
  runtimeKibamMin?: number;
  rideThroughMarginS?: number;
  coordination?: Coordination;
  restart?: Restart; // DCI-300: a load with a power-on profile
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind = "load" | "pdu" | "ups" | "battery";

export interface RackRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface RackMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: RackRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: RackConfig;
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

export interface ConstantInfo {
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
  blurb: string;
}

export interface ConstantsResponse {
  constants: Record<string, ConstantInfo>;
}

// TI-046: how few servers must leave a two-PDU rack.
export interface ShedPlan {
  removed: number[];
  moves: [number, Phase, Phase][];
  worstFailoverPct: number;
}

export interface FailoverPlan {
  worstFailoverPct: number;
  linePct: number;
  keepingPhases: ShedPlan;
  replugging: ShedPlan;
}

// DCI-069: the phase-balance planner's answer (backend/app/planner.py).
export interface PlanRung {
  moves: [number, Phase, Phase][]; // slot index, from, to
  neutralAmps: number;
  worstPhasePct: number;
  feasible: boolean;
}

export interface PlanResponse {
  rungs: PlanRung[]; // rungs[0] is the rack as it stands
  anyFeasible: boolean;
  planningWatts: number[];
  peakTotalW: number;
  lineAmps: number;
  lineW: number;
  ceilingW: number;
  usesPeak: boolean;
  failover?: FailoverPlan; // two PDUs: rungs is then empty
}

// DCI-389: which breaker opens on a short (backend/app/coordination.py).
export type BreakerCurve = "B" | "C" | "D";
export type TripLevel = "no" | "may" | "sure";
export const FEED_AMP_TIERS = [32, 40, 50, 63];
export const WHIP_MM2_TIERS = [1.5, 2.5, 4, 6, 10];

export interface FeedBreaker {
  curve: BreakerCurve;
  amps: number;
}

export interface CoordinationDevice {
  name: string;
  curve: BreakerCurve;
  ratingAmps: number;
  mayAmps: number;
  sureAmps: number;
}

export interface Coordination {
  branch: CoordinationDevice;
  feed?: CoordinationDevice | null;
  limitAmps?: number | null; // selective below this
  limitLoopOhm?: number | null;
  sourceOhm: number;
  cableOhm: number;
  prospectiveFaultAmps: number;
  shorted: boolean;
  faultAmps?: number | null;
  branchTrip?: TripLevel | null;
  feedTrip?: TripLevel | null;
  selective?: boolean | null;
  feedOpened: boolean;
  worstCasePlayed: boolean;
  reason: string;
}

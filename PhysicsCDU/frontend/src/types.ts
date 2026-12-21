import type { Viz } from "@twinsim/twin-ui";
// Wire types for the CDU physics simulator. These mirror the pydantic
// models in backend/app/models.py (snake_case → camelCase).

export type IrcPolicy = "coordinated" | "uncoordinated";
/** What the coordinated controller does once the chillers have stopped. */
export type OutagePolicy = "hold-target" | "flat-cap";
export type TankKind = "mixed" | "stratified";
export type UpsLoad = "cdu_pumps" | "facility_pumps";

export const MAX_TRAY_GROUPS = 6;
export const PUMP_COUNTS = [2, 3];

export interface CduConfig {
  trayGroups: number;
  pumps: number;
  flowSetpointLpm: number;
  minSupplyC: number;
  policy: IrcPolicy;
  outagePolicy: OutagePolicy;
}

export interface Workload {
  utilPct: number;
}

export interface Environment {
  facilitySupplyC: number;
  dewPointC: number;
  /** Most facility water the branch can deliver, % of design flow (10–100). */
  facilityFlowPct: number;
  /** Fouling added to the exchanger's clean resistance, % (0–400). */
  hxFoulingPct: number;
  /** Facility water that keeps circulating after the chillers stop, litres. */
  facilityVolumeL: number;
  tank: TankKind;
  /** Which pumps the UPS carries through a utility loss. */
  ups: UpsLoad[];
}

export type EventAction =
  | "set-util"
  | "set-facility-supply"
  | "set-dew-point"
  | "set-min-supply"
  | "set-facility-flow-cap"
  | "set-fouling"
  | "fail-pump"
  | "restore-pump"
  | "add-tray-group"
  | "remove-tray-group"
  | "chiller-trip"
  | "utility-loss"
  | "chiller-restore"
  | "set-branch-fouling"
  | "set-strainer"
  | "lose-tank-charge"
  | "restore-tank-charge"
  | "load-strainer"
  | "clean-strainer";

export interface SimEvent {
  atS: number;
  action: EventAction;
  index?: number | null;
  value?: number | null;
}

/** The rack manifold as a hydraulic network (DCI-068). Absent = one stream. */
export interface Manifold {
  enabled: boolean;
  layout: "direct" | "reverse";
  headerDMm: number;
  tapPitchM: number;
  kTee: number;
  branchDpKpa: number;
  branchFactor: number[];
  balance: boolean;
  closure: "flow" | "curve";
  headerScale: number;
}

export const DEFAULT_MANIFOLD: Manifold = {
  enabled: true, layout: "reverse", headerDMm: 47, tapPitchM: 0.3, kTee: 0.3,
  branchDpKpa: 50, branchFactor: [1, 1, 1, 1, 1, 1], balance: false,
  closure: "flow", headerScale: 1,
};

export type StationId = "synthetic" | "phoenix" | "london" | "singapore" | "stockholm";

/** Ask for the year view (DCI-079). */
export interface EconomizerRequest {
  station: StationId;
  mode: "setpoint" | "derived";
  heatKw?: number | null;
  approachK?: number | null;
  riseK?: number | null;
  etaC?: number | null;
}

export interface EconomizerYear {
  station: string;
  stationName: string;
  source: string;
  period: string;
  hours: number;
  mode: "setpoint" | "derived";
  tReqC: number;
  heatKw: number;
  approachK: number;
  riseK: number;
  etaC: number;
  chillerOffH: number;
  trimH: number;
  fullChillerH: number;
  chillerMwh: number;
  dewRiskH: number;
  dewPointC: number;
  warmestBinC: number;
  curve: { tReqC: number; chillerOffH: number; chillerMwh: number }[];
}

export interface Scenario {
  config: CduConfig;
  workload: Workload;
  environment: Environment;
  durationS: number;
  events: SimEvent[];
  manifold?: Manifold | null;
  economizer?: EconomizerRequest | null;
  /** Model the strainer and the pressure gauges (TI-045). */
  strainer?: Strainer | null;
  /** Model the expansion tank and the loop's absolute pressure (DCI-318). */
  loopPressure?: LoopPressure | null;
}

/** The expansion tank and the site (DCI-318). Every default is an estimate. */
export interface LoopPressure {
  siteAltitudeM: number;
  /** Loop pressure at the tank's tee when filled, gauge, at 20 °C. */
  tankFillKpaG: number;
  tankGasL: number;
  loopVolumeL: number;
  tankLocation: "suction" | "discharge";
  /** Height of the return manifold's top above the tank's tee. */
  highPointM: number;
  chargeLost: boolean;
}

export const DEFAULT_LOOP_PRESSURE: LoopPressure = {
  siteAltitudeM: 0,
  tankFillKpaG: 150,
  tankGasL: 25,
  loopVolumeL: 200,
  tankLocation: "suction",
  highPointM: 2.5,
  chargeLost: false,
};

export interface Strainer {
  /** Strainer resistance over its clean value at the start of the run. */
  multiplier: number;
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  t: number;
  itLoadKw: number;
  heatRemovedKw: number;
  /** Heat going into the coolant inventory; negative while it gives heat back. */
  storageKw: number;
  hxLoadPct: number;
  facSupplyC: number;
  facReturnC: number;
  facFlowLpm: number;
  secSupplyC: number;
  secReturnC: number;
  secFlowLpm: number;
  /** Coolant leaving the exchanger plates. */
  hxOutC: number;
  /** Cold-end gap: coolant out minus facility water in. */
  approachC: number;
  /** Hot-end gap: coolant in (return) minus facility water out. */
  hotEndGapC: number;
  facDtC: number;
  facValvePct: number;
  facValveSaturated: boolean;
  facFlowCapPct: number;
  foulingPct: number;
  uaKwPerK: number;
  hxNtu: number;
  hxEffectiveness: number;
  rChipKPerKw: number;
  secSupplySteadyC: number;
  pumpSpeedPct: number;
  pumpsAlive: number;
  pumpPowerKw: number;
  groupsPresent: number;
  groupsOnline: number;
  bankStatus: ("absent" | "online" | "tripped")[];
  trips: number;
  capPct: number;
  capping: boolean;
  chipTempC: number;
  chipSteadyC: number;
  deliveredKwh: number;
  dewMarginC: number;
  floorActive: boolean;
  /** Ride-through: false while the chillers are stopped. */
  facilityCooling: boolean;
  facilityPumpsOn: boolean;
  /** Circulating facility water during an outage; null otherwise. */
  facilityWaterC: number | null;
  facilityStoredKj: number | null;
  /** Closed-form seconds left to the silicon target at this tick's heat. */
  rideThroughS: number | null;
  /** Seconds left until the facility water passes the CDU's rated inlet. */
  ratedLeftS: number | null;
  heatBudgetKj: number | null;
  /** Work since the chillers stopped, in seconds of uncapped running. */
  workFullS: number | null;
  regionTemps: Record<string, number>;
  /** The strainer model (TI-045); present only when it is on. */
  strainerDpKpa?: number;
  hxDpKpa?: number;
  pumpHeadKpa?: number;
  /** Loop pressure (DCI-318); present only when the run models it. */
  tankKpaG?: number;
  suctionKpaAbs?: number;
  vapourKpa?: number;
  npshaM?: number;
  npshrM?: number;
  npshrQuadraticM?: number;
  /** Absent while no pump is running. */
  npshRatio?: number;
  cavitating?: boolean;
  /** The flow cavitation held the pumps to; absent when it did not. */
  npshLimitedLpm?: number;
  highPointKpaAbs?: number;
  highPointBelowRoom?: boolean;
  roomKpaAbs?: number;
  /** The manifold (DCI-068); present only when the run carries one. */
  bankFlowLpm?: number[];
  bankOutletC?: number[];
  bankChipC?: number[];
  manifoldDpKpa?: number;
  manifoldHydraulicW?: number;
  manifoldEpsilon?: number;
  worstBank?: number | null;
  hottestBank?: number | null;
  flowSpreadPct?: number;
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakItKw: number;
  steadyItKw: number;
  peakChipC: number;
  minCapPct: number;
  cappedSeconds: number;
  trips: number;
  deliveredKwh: number;
  rideThroughMin: number | null;
  ratedMin: number | null;
  siliconTargetAtS: number | null;
  facilityLimitAtS: number | null;
  siliconTripAtS: number | null;
  workFullS: number | null;
  tripped: boolean;
  economizer?: EconomizerYear | null;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  viz?: Viz | null;
}

export type RegionKind =
  | "facility" | "pipe" | "hx" | "pump"
  | "controller" | "manifold" | "tray";

export interface LoopRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface LoopMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: LoopRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: CduConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  answer: string;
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

// --- The leak bench (DCI-123) ---------------------------------------------

export interface LeakRequest {
  leakMlMin: number;
  leakStartH: number;
  days: number;
  seed: number;
  realistic: boolean;
}

export interface LeakRun {
  request: LeakRequest;
  detectors: {
    id: string;
    label: string;
    thresholdMl: number;
    minRateMlMin: number;
    alarmH: number | null;
    falseAlarmH: number | null;
  }[];
  fHat: number;
  series: {
    tH: number;
    utilPct: number;
    pressureBarg: number;
    tankLiquidL: number;
    leakedL: number;
    statMl: (number | null)[];
    marginNowL: number;
    marginColdL: number;
    marginFullL: number;
  }[];
  alarmLiquidL: number;
  coldZeroH: number | null;
  fullZeroH: number | null;
  states: {
    state: string;
    meanCoolantC: number;
    pressureBarg: number;
    tankLiquidL: number;
    dvDpLPerBar: number;
  }[];
}

// --- Suction pressure and cavitation (DCI-318), GET /api/npsh ---------------

export interface NpshCase {
  id: string;
  label: string;
  pAtmKpa: number;
  tankKpaG: number;
  suctionLossKpa: number;
  returnC: number;
  pumps: number;
  npshaM: number;
  npshrSpecM: number;
  ratioSpec: number;
  npshrM: number;
  ratio: number;
}

export interface NpshTables {
  constants: Record<string, ConstantInfo>;
  cases: NpshCase[];
}

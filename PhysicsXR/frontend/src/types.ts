// Wire types for the XR rugged-edge simulator. These mirror the pydantic
// models in backend/app/models.py (snake_case → camelCase).

export type Platform = "xr8000" | "xr4000" | "xr7620";
// PowerEdge XR7620 only (DCI-107).
export type Access = "front" | "rear";
export type GpuModel = "a30" | "a100" | "a800" | "intel-300" | "l40s";
export type Optics = "none" | "qsfp70" | "qsfp85" | "sfp";
export type StorageMedia = "e3s" | "u2-nvme" | "micron-7400-480" | "micron-7400-960";
export type DriveType = "ssd" | "hdd";
export type ThermalConfig = "standard" | "extended";
export type Redundancy = "1+0" | "1+1";
export type Feed = "ac" | "dc48";
export type Dust = "clean" | "moderate" | "heavy";
export type Vibration = "none" | "roadside" | "vehicle";

export const PLATFORM_TDP_TIERS: Record<Platform, number[]> = {
  xr8000: [125, 150, 185, 205],
  xr4000: [65, 80, 100, 122],
  xr7620: [125, 165, 195, 225],
};
export const PSU_CAPACITIES = [800, 1100, 1400];
// The XR7620's own units; its 1800 W supply needs 200 to 240 V and this
// model's feed is 120 V.
export const XR7620_PSU_CAPACITIES = [1100, 1400];
export const DIMM_COUNTS = [2, 4, 8];

export interface ServerConfig {
  platform: Platform;
  cpuTdpW: number;
  thermalConfig: ThermalConfig;
  dimms: number;
  driveType: DriveType;
  drives: number;
  accelsSingleWide: number;
  ioCardW: number;
  psuCount: number;
  psuCapacityW: number;
  redundancy: Redundancy;
  // XR7620 only; the other platforms ignore these.
  access: Access;
  accelsDoubleWide: number;
  gpuModel: GpuModel;
  optics: Optics;
  storageMedia: StorageMedia;
  // The feed (TI-042): absent means the AC line.
  feed?: Feed;
  cableOhm?: number;
  batteryAh?: number;
  batteryStartPct?: number;
  // The fan wall (DCI-298): absent means the linear rule.
  airflowModel?: AirflowModel;
  fanBackflow?: FanBackflow;
  // DCI-298 §5: absent means one speed for every fan.
  fanZoning?: FanZoning;
  // The supply's full-load point (DCI-275): absent means the earlier 94%.
  psuCurve?: "earlier" | "certified";
}

export type AirflowModel = "linear" | "network";
export type FanBackflow = "stopped" | "flap";
export type FanZoning = "common" | "zone-first";

export interface Workload {
  cpuPct: number;
  memPct: number;
  storagePct: number;
  accelPct: number;
}

export interface Environment {
  inletC: number;
  altitudeM: number;
  dust: Dust;
  filterMonths: number;
  vibration: Vibration;
  // Site air (DCI-288): absent means the model is off.
  rhPct?: number;
  silverRateAMonth?: number;
  copperRateAMonth?: number;
  chemFilterEff?: number;
  poweredFraction?: number;
  // Air density (DCI-320): absent means the constant 1.2 kg/m³ less 9% per km.
  airModel?: "constant" | "ideal-gas";
}

export type EventAction =
  | "set-workload"
  | "kill-fan"
  | "restore-fan"
  | "kill-psu"
  | "set-inlet"
  | "set-filter-months"
  | "clean-filter"
  | "voltage-sag"
  | "pull-fan"
  | "fit-blank"
  | "set-humidity";

export interface SimEvent {
  atS: number;
  action: EventAction;
  index?: number | null;
  value?: number | null;
  seconds?: number | null;
  workload?: Workload | null;
}

export interface Scenario {
  config: ServerConfig;
  workload: Workload;
  environment: Environment;
  durationS: number;
  events: SimEvent[];
  // true = the run opens on a sled already settled at this load and ambient;
  // false = cold start (parts at ambient, fans at the floor).
  warmStart?: boolean;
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
  poweredOn: boolean;
  cpuPowerW: number;
  accelPowerW: number;
  dimmPowerW: number;
  drivePowerW: number;
  ioPowerW: number;
  platformPowerW: number;
  fanPowerW: number;
  gpuPowerW: number;
  dcPowerW: number;
  acPowerW: number;
  psuEfficiency: number;
  psuLoadPct: number;
  alivePsus: number;
  inputVPct: number;
  inputCurrentA: number;
  fanRpmPct: number;
  aliveFans: number;
  airflowCfm: number;
  foulingPct: number;
  // The same airflow through a clean filter; the difference is what the dust adds.
  fanPowerCleanW: number;
  // Fans at their cap: the dust now costs temperature, not watts.
  fanCeiling: boolean;
  inletEffectiveC: number;
  cpuTempC: number;
  accelTempC: number;
  gpuTempC: number;
  driveTempC: number;
  exhaustC: number;
  deltaTC: number;
  cpuThrottling: boolean;
  accelThrottling: boolean;
  perfLostPct: number;
  accelPerfLostPct: number;
  gpuThrottling: boolean;
  gpuPerfLostPct: number;
  storagePerfLostPct: number;
  regionTemps: Record<string, number>;
  // -48 V battery feed only (TI-042).
  inputVoltageV?: number;
  batteryVoltageV?: number;
  batteryPct?: number;
  cableLossW?: number;
  // Network airflow model only (DCI-298): air through each duct behind the
  // fan wall, air returned to the front through dead fans, and how far the
  // most-starved duct is below its healthy air at this speed.
  zoneCfm?: Record<string, number>;
  backflowCfm?: number;
  nearZoneShortfallPct?: number;
  // Zone-first fan control only: each duct's fan speed, and the part its
  // loop watches.
  zoneRpmPct?: Record<string, number>;
  zoneTempC?: Record<string, number>;
  // Site-air model only (DCI-288).
  boardRhPct?: number;
  dewPointC?: number | null;
  condensing?: boolean;
}

export interface MetalLife {
  metal: string;
  couponRateAMonth: number;
  severity: string;
  onRatio: number;
  boardRateAMonth: number;
  offOverOn: number | null;
  medianYears: number | null;
  lossFiveYearsPct: number;
  yearsToOnePct: number | null;
}

export interface SiteAir {
  isaClass: string;
  inletRhPct: number;
  boardRhPct: number;
  dewPointC: number | null;
  condensingSeconds: number;
  wetDustOff: boolean;
  wetDustOn: boolean;
  poweredFraction: number;
  chemFilterEff: number;
  metals: MetalLife[];
  bindingMetal: string;
  lossFiveYearsPct: number;
  lifeSensitivity: Record<string, number>;
  lossSigmaSensitivity: number;
  note: string;
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  // -48 V battery feed only (TI-042).
  batteryDropoutV?: number;
  disconnectV?: number;
  supplyMinV?: number;
  strandedPct?: number;
  peakDcW: number;
  peakAcW: number;
  steadyDcW: number;
  steadyCpuTempC: number;
  throttleSeconds: number;
  shutdown: boolean;
  shutdownReason: string;
  // XR7620 only: the ceiling Dell's restriction tables give the build.
  ceilingC: number | null;
  ceilingPart: string;
  ceilingTable: string;
  ceilingNote: string;
  // Site-air model only (DCI-288).
  siteAir?: SiteAir;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "filter" | "storage" | "cooling" | "memory" | "cpu"
  | "accel" | "io" | "power" | "management";

export interface ThermalRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface ChassisMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ThermalRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: ServerConfig;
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
  psuEfficiencyCurve: [number, number][];
  psuCurveSource: string;
}

// --- Spares kit (DCI-074): mirrors backend/app/spares.py -------------------

export type SparesPolicy = "roll" | "wait";

export interface SparesSite {
  servers: number;
  visitDays: number;
  rollCost: number;
  policy: SparesPolicy;
}

export interface SparesKitRow {
  spares: number;
  stockoutPct: number;
  expectedShort: number;
  degradedPartDays: number;
  cost: number;
}

export interface SparesDegraded {
  modelled: boolean;
  shutdown: boolean;
  extraWallW: number;
  workLostPct: number;
  dayCost: number;
  text: string;
}

export interface SparesPart {
  part: "fan" | "psu" | "drive";
  label: string;
  perServer: number;
  installed: number;
  afrRefPct: number;
  afrRefEstimated: boolean;
  afrRefSource: string;
  wear: { multiplier: number; rpmFactor: number; tempFactor: number; vibFactor: number };
  afrPct: number;
  mu: number;
  recommended: number;
  atLimit: boolean;
  stockoutPct: number;
  stockoutPctOneFewer: number | null;
  holdCost: number;
  expectedCost: number;
  table: SparesKitRow[];
  reason: string;
  degraded: SparesDegraded;
  cleanFilterMu: number | null;
  cleanFilterStockoutPct: number | null;
}

export interface SparesPlan {
  site: SparesSite;
  conditions: {
    conditions: { rpmMeanPct: number; inletC: number; driveTempC: number };
    dust: Dust;
    filterMonthsStart: number;
    filterMonthsEnd: number;
    foulingStartPct: number;
    foulingEndPct: number;
    rpmStartPct: number;
    rpmEndPct: number;
    fansAtCap: boolean;
    survives: boolean;
    note: string;
  };
  parts: SparesPart[];
  kitCost: number;
  caveats: string[];
}

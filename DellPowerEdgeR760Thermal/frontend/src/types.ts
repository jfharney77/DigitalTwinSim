// Wire types for the R760 thermal simulator. These mirror the pydantic
// models in backend/app/models.py (snake_case → camelCase).

export type Heatsink = "standard" | "high-performance";
export type FanKit = "standard" | "gold";
export type Chassis = "12x3.5" | "24x2.5" | "16xE3.S";
export type Redundancy = "1+0" | "1+1";
export type PsuMode = "shared" | "hot-spare";
export type PsuId = "psu-a" | "psu-b";
export type PsuStatus = "active" | "asleep" | "failed" | "off";
export type FanController = "integral" | "pi" | "pi-fixed";

export const CPU_TDP_TIERS = [125, 150, 185, 205, 250, 270, 300, 330, 350];
export const PSU_CAPACITIES = [800, 1100, 1400, 2400];
export const DIMM_COUNTS = [8, 16, 24, 32];

export interface ServerConfig {
  sockets: number;
  cpuTdpW: number;
  heatsink: Heatsink;
  fanKit: FanKit;
  dimms: number;
  chassis: Chassis;
  drives: number;
  gpusDoubleWide: number;
  accelsSingleWide: number;
  ioCardW: number;
  psuCount: number;
  psuCapacityW: number;
  redundancy: Redundancy;
  // Hot spare (DCI-065). All three are absent on a build that leaves them
  // at their defaults (shared, psu-a, 0 W); see hotSpare.ts normalizeConfig.
  psuMode?: PsuMode;
  primaryPsu?: PsuId;
  psuSleepW?: number;
  // Fan loop (DCI-098). All three are absent on a build that leaves them at
  // their defaults (integral, 0 s, 0 s); see fanLoop.ts normalizeFanLoop.
  fanController?: FanController;
  sensorLagS?: number;
  fanLagS?: number;
}

export interface Workload {
  cpuPct: number;
  memPct: number;
  storagePct: number;
  gpuPct: number;
}

export type RecirculationMode = "fixed" | "aisle";

export interface Environment {
  inletC: number;
  altitudeM: number;
  recirculationPct: number;
  blockedIntakePct: number;
  // Contained aisle (DCI-078). All four are absent on an environment that
  // leaves them at their defaults (fixed, 20, 1.0, 0.03 m²); see aisle.ts
  // normalizeEnvironment.
  recirculationMode?: RecirculationMode;
  rowServers?: number;
  supplyRatio?: number;
  leakAreaM2?: number;
  // DCI-320: absent means the constant 1.2 kg/m³ less 9% per 1,000 m.
  airModel?: "constant" | "ideal-gas";
  // The room and one loss of cooling (DCI-283). Absent: no room. Read by
  // POST /api/ridethrough, and by the engine only in a run with a
  // "cooling-stop" event (its sizes and onUps; the events give the times).
  room?: RoomSettings | null;
}

export type OnUps = "none" | "fans" | "fans-and-pumps";
export type EnvelopeKind = "concrete" | "gypsum" | "fixed" | "none";

export interface RoomSettings {
  volumeM3: number;
  envelopeM2: number;
  envelope: EnvelopeKind;
  coilWaterL: number;
  loopWaterM3: number;
  onUps: OnUps;
  stopAtS: number;
  restartAfterS: number | null;
}

export type EventAction =
  | "set-workload"
  | "kill-fan"
  | "restore-fan"
  | "kill-psu"
  | "set-inlet"
  | "set-recirculation"
  | "set-blocked-intake"
  | "set-supply-ratio"
  | "set-leak-area"
  | "set-power-cap"
  | "cooling-stop"
  | "cooling-start";

export interface SimEvent {
  atS: number;
  action: EventAction;
  index?: number | null;
  value?: number | null;
  workload?: Workload | null;
}

export interface Scenario {
  config: ServerConfig;
  workload: Workload;
  environment: Environment;
  durationS: number;
  events: SimEvent[];
  // A cap on wall watts (TI-104). Absent when there is none.
  powerCapW?: number;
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
  gpuPowerW: number;
  dimmPowerW: number;
  drivePowerW: number;
  ioPowerW: number;
  platformPowerW: number;
  fanPowerW: number;
  dcPowerW: number;
  acPowerW: number;
  psuEfficiency: number;
  psuLoadPct: number;
  alivePsus: number;
  fanRpmPct: number;
  aliveFans: number;
  airflowCfm: number;
  // Mass flow behind the CFM figure, and the heat the air carries this
  // tick (equals dcPowerW once temperatures settle).
  massFlowKgps: number;
  airHeatW: number;
  cpuUtilPct: number;
  cpuBoosting: boolean;
  inletEffectiveC: number;
  cpuTempC: number;
  gpuTempC: number;
  driveTempC: number;
  exhaustC: number;
  deltaTC: number;
  cpuThrottling: boolean;
  gpuThrottling: boolean;
  perfLostPct: number;
  regionTemps: Record<string, number>;
  // Present only on a run with a power cap (TI-104).
  powerCapW?: number | null;
  capClampPct?: number;
  capHeadroomW?: number | null;
  capUnmet?: boolean;
  // Present only on a hot-spare build's trace: [PSU 1, PSU 2].
  spareAwake?: boolean;
  psuLoadsPct?: number[];
  psuStatus?: PsuStatus[];
  // Present only in aisle mode (DCI-078). The camel-case alias of the
  // backend's "_m3s" is "M3S".
  aislePressurePa?: number;
  recircPct?: number;
  recircM3S?: number;
  bypassM3S?: number;
  aisleSupplyM3S?: number;
  aisleServerM3S?: number;
  aisleBistable?: boolean;
  // Present only on a run with a cooling-stop event (DCI-283).
  roomAirC?: number;
  metalC?: number;
  coilWaterC?: number;
  loopWaterC?: number;
  cooling?: "running" | "stopped" | "restarted";
  coolingOnUps?: OnUps;
  rideThroughS?: number | null;
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakDcW: number;
  peakAcW: number;
  steadyDcW: number;
  steadyCpuTempC: number;
  throttleSeconds: number;
  shutdown: boolean;
  shutdownReason: string;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "storage" | "cooling" | "memory" | "cpu"
  | "gpu" | "io" | "power" | "management";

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
  // The honesty note — served leveled like every other block of prose.
  limitations: string;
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

// Illustrative air field (backend/app/airfield.py, POST /api/airfield).
export interface AirKernel {
  deadFans: number[];
  flowShares: number[];
  shapes: number[][];
}

export interface AirFrame {
  t: number;
  kernel: number;
  inletC: number;
  riseK: number[];
}

export interface AirFieldResponse {
  label: string;
  note: string;
  cols: number;
  rows: number;
  width: number;
  height: number;
  sources: string[];
  rowFan: number[];
  kernels: AirKernel[];
  frames: AirFrame[];
}

// --- Why the fans hunt (DCI-098), POST /api/fanloop -----------------------

export interface FanLoopRun {
  controller: FanController;
  fanRpmPct: number[];
  cpuTempC: number[];
  reversals: number;
  fanEnergyKj: number;
  peakCpuC: number;
  throttleS: number;
  shutdown: boolean;
  settledAtS: number;
}

export interface LoopMargin {
  controller: FanController;
  lags: string;
  gain: number;
  crossoverRadS: number;
  phaseMarginDeg: number;
  gainMarginDb: number | null;
  stable: boolean;
}

export interface FanLoopPrediction {
  atS: number;
  fanRpmPct: number;
  plantGainKPerPct: number;
  kp: number;
  tauS: number;
  poleModulus: number;
  periodS: number | null;
  dampingRatio: number;
  envelopeSettleS: number;
  realPoleGainBound: number;
  measuredPeriodS: number | null;
  margins: LoopMargin[];
}

export interface FanLoopResponse {
  scenario: Scenario;
  runs: FanLoopRun[];
  prediction: FanLoopPrediction;
  note: string;
}

// --- When the cooling stops (DCI-283) ---------------------------------------

export interface RoomNumbers {
  racks: number;
  airKjPerK: number;
  metalKjPerK: number;
  metalWPerK: number;
  coilKjPerK: number;
  loopKjPerK: number;
  coilWPerK: number;
  pumpWPerK: number;
  envelopeWPerK: number;
  coilWaterC: number;
  loopWaterC: number;
}

export interface RoomLine {
  id: string;
  label: string;
  tempC: number;
}

export interface RoomCrossing {
  line: string;
  afterS: number | null;
}

export interface RoomServerResponse {
  throttleAfterS: number | null;
  shutdownAfterS: number | null;
  shutdownReason: string;
  peakFanRpmPct: number;
  peakRowHeatW: number;
}

export interface RideThroughVariant {
  onUps: OnUps;
  airC: number[];
  metalC: number[];
  coilWaterC: number[];
  loopWaterC: number[];
  rowHeatW: number[];
  rideThroughS: (number | null)[];
  peakAirC: number;
  peakAfterS: number;
  crossings: RoomCrossing[];
  unbroken: RoomCrossing[];
  server: RoomServerResponse;
  couplingResidualK: number;
}

export interface RoomSensitivity {
  id: string;
  label: string;
  low: string;
  high: string;
  lowS: number | null;
  highS: number | null;
}

export interface RideThroughResponse {
  scenario: Scenario;
  settings: RoomSettings;
  rowServers: number;
  serverHeatW: number;
  rowHeatW: number;
  supplyC: number;
  stopAtS: number;
  restartAtS: number | null;
  room: RoomNumbers;
  lines: RoomLine[];
  variants: RideThroughVariant[];
  baseS: number | null;
  shortestS: number | null;
  longestS: number | null;
  sensitivity: RoomSensitivity[];
  minLoopM3: number | null;
  coupledScenario: Scenario;
  constants: Record<string, ConstantInfo>;
  note: string;
}

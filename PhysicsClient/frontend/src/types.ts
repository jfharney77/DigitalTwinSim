// Wire types for the client-device physics simulator. These mirror the
// pydantic models in backend/app/models.py (snake_case → camelCase).

export type Product = "alienware" | "promax" | "pro";
export type FormFactor = "laptop" | "desktop" | "aio";
export type PsuClass = "bronze" | "gold" | "platinum";
export type PerfMode = "quiet" | "balanced" | "performance";
export type InferenceEngine = "cpu" | "gpu" | "npu";

export const LAPTOP_CPU_PL1 = [45, 55, 65];
export const DESKTOP_CPU_PL1 = [65, 125, 150];
export const LAPTOP_GPU_TGP = [0, 50, 80, 115, 140, 175]; // 50: Pro Max 14 (DCI-157)
export const DESKTOP_GPU_TGP = [0, 200, 300, 450];
// The Pro 24 All-in-One (DCI-162): one processor tier, two internal supplies,
// and the burst (turbo) limits its build panel offers.
export const AIO_PSU_W = [160, 240];
export const AIO_PL2_W = [65, 80, 95, 105, 121];
export const BATTERY_WH = [68, 72, 90, 96, 97];
export const CHARGER_W = [100, 130, 165, 180, 240, 280, 330];
export const DESKTOP_PSU_W = [750, 1000, 1500];

// What the shell is made of where it is touched (DCI-105). "not-stated" is
// the default: no contact temperature is computed for it.
export type ShellMaterial = "not-stated" | "aluminium" | "magnesium-alloy" | "glass" | "abs";
export type SkinCapMode = "surface" | "contact";
export interface Shell {
  palmRest: ShellMaterial;
  underside: ShellMaterial;
}

export interface DeviceConfig {
  product: Product;
  formFactor: FormFactor;
  cpuPl1W: number;
  gpuTgpW: number;
  npu: boolean;
  ramGb: number;
  nvmeCount: number;
  batteryWh: number;
  batteryHealthPct: number;
  chargerW: number;
  psuCapacityW: number;
  shell?: Shell;                 // omitted = not stated
  skinCapMode?: SkinCapMode;     // omitted = "surface"
  panelW?: number;               // a built-in panel's draw (all-in-one)
  psuClass?: PsuClass | null;    // internal supply's 80 PLUS class
  cpuPl2W?: number | null;       // burst limit; omitted = PL1 x the multiplier
  fanCount?: number | null;      // omitted = the form factor's
  // Device-class rows (DCI-317, DCI-292, DCI-287); each omitted while unset.
  restW?: number | null;         // everything but CPU, GPU, NPU and fans
  chassisBudgetW?: number | null; // sustained silicon budget on a desk
  convertible?: boolean;         // a hinge that reaches tent, stand and tablet
  shellAreaMm2?: number | null;  // footprint; sets the skin resistance
  gpuCores?: number | null;      // CUDA cores of the fitted GPU
  sinkMinW?: number | null;      // the laptop takes nothing below this
  sinkMaxW?: number | null;      // and no more than this
  // DCI-305 / DCI-282, on the wire only when set.
  chargeCurve?: "standard" | "express" | "boost" | null;  // the shared charge curve
  adapterId?: string | null;     // a named power brick with its own loss curve
  adapterPlacement?: "free" | "desk" | "cushion" | null;
}

export type Posture = "desk" | "lap" | "tent" | "stand" | "tablet-held" | "tablet-flat";

export interface Workload {
  cpuPct: number;
  gpuPct: number;
  npuPct: number;
  inference?: boolean;   // a local LLM (tokens) rather than a game (FPS)
}

export interface Environment {
  ambientC: number;
  onLap: boolean;
  perfMode: PerfMode;
  pluggedIn: boolean;
  startChargePct: number;
  roomDba?: number | null;       // background level; omitted = the model's 20 dB(A)
  dustPct?: number;              // airflow lost to dust (TI-031); omitted = 0
  posture?: Posture | null;      // omitted = the on-lap switch is the only posture
}

export type EventAction =
  | "set-workload"
  | "unplug"
  | "plug-in"
  | "set-ambient"
  | "set-on-lap"
  | "set-mode"
  | "set-charger"
  | "clean-filter"
  | "set-posture";

export interface SimEvent {
  atS: number;
  action: EventAction;
  value?: number | null;
  mode?: PerfMode | null;
  workload?: Workload | null;
  posture?: Posture | null;
}

export interface Scenario {
  config: DeviceConfig;
  workload: Workload;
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

export type PlState =
  | "idle" | "pl2-boost" | "pl1" | "skin-limited" | "budget-limited" | "adapter-limited";

export interface SimState {
  t: number;
  poweredOn: boolean;
  cpuPowerW: number;
  gpuPowerW: number;
  npuPowerW: number;
  basePowerW: number;
  fanPowerW: number;
  systemPowerW: number;
  acInputW: number;
  batteryDischargeW: number;
  chargeW: number;
  batteryPct: number;
  runtimeMin: number;
  psuEfficiency: number;
  plState: PlState;
  boostLeftS: number;            // s left in the PL2 window as the tick starts
  cpuTempC: number;
  gpuTempC: number;
  skinTempC: number;
  skinContactC: number | null;   // first seconds of a touch; null = material not stated
  skinContactLongC: number;      // a long contact: the surface temperature
  onLap: boolean;
  fanRpmPct: number;
  noiseDba: number;
  cpuThrottling: boolean;
  gpuThrottling: boolean;
  fpsProxy: number;
  tokensPerS: number;
  tokensPerJoule: number;        // per engine watt
  systemTokensPerJoule: number;  // per system watt — what the battery sees
  activeEngine: InferenceEngine | null;
  regionTemps: Record<string, number>;
  panelPowerW?: number;          // only where a panel is modeled apart
  airflowPct?: number;           // only in a run that starts with dust
  // Only in a run that names a posture (DCI-317).
  posture?: Posture;
  postureBudgetW?: number;
  touchedMaterial?: string | null;
  governingLimit?: string;
  // Only for a GPU with a stated core count (DCI-292).
  gpuClockPct?: number;
  renderRatePct?: number;
  // Only for a device with a charging window (DCI-287).
  adapterAvailableW?: number;
  // Only for a pack on the shared charge curve (DCI-305).
  chargeStage?: "cc" | "cv" | "done" | "idle";
  // Only for a named power brick (DCI-282).
  adapterLossW?: number;
  adapterWallW?: number;
  adapterSurfaceC?: number;
}

export interface AllowanceCell { allowanceW: number; turboHeldW: number; refused: boolean }
export interface AllowanceRow {
  supply: string; ratingW: number; card: string; gpuW: number;
  rest90: AllowanceCell; rest50: AllowanceCell;
}
export interface AdapterRiseRow {
  placement: string; label: string; hWM2K: number; areaCm2: number; tauMin: number;
  rises: { outW: number; riseK: number }[];
}

// GET /api/devices: one sheet per added product.
export interface DeviceFact {
  value: number | string;
  unit: string;
  source: string;
  estimated: boolean;
  label: string;
}

export interface PostureRow {
  posture: Posture;
  label: string;
  touches: string;
  intakeOpen: boolean;
  factor: number;
  budgetW: number;
  aboveMinAssuredW: number;
}

export interface ChargeRow {
  chargerW: number;
  takenW: number;
  idleMin: number | null;
  officeMin: number | null;
  sustainedMin: number | null;
  turboBatteryW: number;
}

export interface DeviceSheet {
  id: string;
  name: string;
  model: string;
  lesson: string;
  presetIds: string[];
  scenarioId: string;
  facts: Record<string, DeviceFact>;
  notPublished: string[];
  notes: string[];
  tables: {
    postures?: PostureRow[];
    firstTouch?: { material: string; effusivity: number; surfaceAtCapC: number }[];
    floorFactor?: number;
    skinCapC?: number;
    ceilingRatio?: number;
    cappedLead?: number;
    uncappedLead?: number;
    leadBand?: { alpha: number; lead: number }[];
    fullClockW?: { rtx1000: number; rtx2000: number };
    upgradeUsd?: number;
    chargeTo80?: ChargeRow[];
    windowW?: [number, number];
    // DCI-305
    chargePacks?: { wh: number; fixedCRate: number; fixedTo80Min: number; expressW: number; expressTo80Min: number; boostTo35Min: number }[];
    chargeModes?: { mode: string; ccCRate: number; kneePct: number; to80Min: number; to100Min: number; estimated: boolean }[];
    chargeTaperTauMin?: number;
    // DCI-282
    adapterLoss?: { outW: number; lossW: number; wallW: number; efficiencyPct: number }[];
    adapterRise?: AdapterRiseRow[];
    adapterAverageEfficiencyPct?: number;
    adapterVolumeCm3?: number;
    adapterRatedW?: number;
    adapterRatedRoomMaxC?: number;
    flatWallAt100W?: number;
    // DCI-297
    allowance?: AllowanceRow[];
    allowanceRestsW?: number[];
    cpuTurboW?: number;
    cpuBaseW?: number;
    supplyCompare?: Record<string, number>;
  };
}

export interface DevicesResponse {
  devices: DeviceSheet[];
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakSystemW: number;
  steadySystemW: number;
  fpsMinute1: number;
  fpsMinute15: number;
  minBatteryPct: number;
  throttleSeconds: number;
  shutdown: boolean;
  shutdownReason: string;
  extraNoiseDb?: number;         // only in a run with dust (TI-031)
  sustainedLostW?: number;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  boostWindowS: number;          // the PL2 window's length (an estimate)
  roomDba: number;               // the room's background level this run used
}

export type RegionKind =
  | "cpu" | "gpu" | "npu" | "memory" | "storage" | "battery"
  | "cooling" | "power" | "board" | "skin" | "display";

export interface DeviceRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface DeviceMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DeviceRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  comparePresetId?: string | null;
  config: DeviceConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface PageIntro {
  heading: string;
  text: string;
  terms: { term: string; meaning: string }[];
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
  comparePresetId?: string | null;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

// Client-brand map (physics_specs/10 §8 — static explainer page).

export interface Brand {
  id: string;
  name: string;
  formerly: string;
  audience: string;
  tiers: string[];
  description: string;
}

export interface BrandMap {
  overview: string;
  namingNote: string;
  sinceNote: string;
  brands: Brand[];
  sources: { label: string; url: string }[];
}

// --- Battery aging (DCI-063) ------------------------------------------------
export type ChargeMode = "standard" | "express" | "primarily-ac" | "adaptive" | "custom";

export interface AgingSegment {
  kind: "hold" | "cycle";
  hours: number;
  tempC: number;
  cycles: number;
  dod: number;
}

export interface AgingProfile {
  chargeMode: ChargeMode;
  days: number;
  segments: AgingSegment[];
  acHoldPct: number;
  customStartPct?: number | null;
  customStopPct?: number | null;
}

export interface AgingApplied {
  hours: number;
  socPct: number;
  tempC: number;
  cycles: number;
  dod: number;
  meanSocPct: number;
}

export interface AgingResult {
  healthPct: number;
  calendarLossPct: number;
  cycleLossPct: number;
  monthly: number[];
  yearsTo80: number | null;
  batteryHealthPct: number;
  applied: AgingApplied[];
  modelLabel: string;
  modelSource: string;
  estimated: boolean;
  notes: string[];
}

export interface AgingPreset {
  id: string;
  name: string;
  summary: string;
  profile: AgingProfile;
  result: AgingResult;
}

export interface AgingInfo {
  presets: AgingPreset[];
  chargeModes: ChargeMode[];
  modelLabel: string;
  modelSource: string;
  ocvTable: number[][];
  notes: string[];
}

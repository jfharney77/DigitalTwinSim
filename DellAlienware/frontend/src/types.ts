import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Alienware m18 digital twin. These hand-mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase, per the normative contract (dellalienware_api_contract.md).

// --- Catalog ---

export type Connector = "barrel" | "usbc";

export interface AdapterOption {
  id: string;
  name: string;
  watts: number;
  connector: Connector;
  voltage: number;
  amps: number;
  recognized: boolean; // false models a failed PSID handshake / third-pin damage
  description: string;
}

export interface Battery {
  wh: number;
  cells: number;
  voltage: number;
  expressCharge: boolean;
}

export interface LaptopProfile {
  id: string;
  name: string;
  family: string;
  cpu: string;
  cpuMaxW: number;
  gpu: string;
  gpuTgpW: number;
  battery: Battery;
  adapters: AdapterOption[];
  defaultAdapterId: string;
  idleW: number;
  anatomyId: string; // ties profile → anatomy floorplan
  description: string;
}

// --- Which adapter covers the machine (GET /api/coverage) ---

export interface Coverage {
  cpuW: number;
  gpuW: number;
  systemW: number;
  headroomW: number;
  shortfallW: number;
  hoursToFloor: number | null; // null when the adapter covers the draw
}

export interface CoverageRow {
  adapterId: string;
  adapterName: string;
  adapterW: number;
  graphicsCoveredW: number;
  graphicsRoomW: number;
  game: Coverage;
  fullLoad: Coverage;
  chargeWGame: number;
}

export interface CoverageSweepPoint {
  gpuW: number;
  withinLimits: boolean;
  cells: { adapterId: string; shortfallW: number; hoursToFloor: number | null }[];
}

export interface ProfileCoverage {
  profileId: string;
  profileName: string;
  family: string;
  gpu: string;
  restW: number;
  cpuBaseW: number;
  gpuMaxW: number;
  gpuCeilingW: number;
  combinedCapW: number | null;
  batteryWh: number;
  floorPct: number;
  thermalMode: ThermalMode;
  rows: CoverageRow[];
  sweep: CoverageSweepPoint[];
  note: string;
}

// --- Simulation ---

// The hybrid-power clock for one adapter at the chosen mode and workload,
// counted from the start battery level.
export interface HybridRow {
  adapterId: string;
  adapterName: string;
  recognized: boolean;
  batteryW: number; // 0 when the adapter covers the load
  drainPctPerHour: number | null;
  minutesToFloor: number | null;
}

export type ThermalMode = "quiet" | "balanced" | "performance" | "fullSpeed";
export type WorkloadKind = "idle" | "gaming" | "fullLoad";

export interface Scenario {
  profileId: string;
  adapterId: string;
  startBatteryPct: number; // 0..100
  thermalMode: ThermalMode;
  workload: WorkloadKind;
  // DCI-305: absent means the fixed 90 W or 60 W.
  chargeRule?: ChargeRule;
}

export type ChargeRule = "fixed" | "shared";

export interface SimulateRequest {
  scenario: Scenario;
}

// Phase machine (monotonic, never regresses):
//   off → detect → handshake → budget → charge → boot → load → steady
// The charging-diagnostics trace (#scenario=charge-taper-diagnostics) runs
//   off → detect → handshake → budget → charge → cap → taper → load → heat
//   → resume → swap → steady
export type PowerPhase =
  | "off"
  | "detect"
  | "handshake"
  | "budget"
  | "charge"
  | "boot"
  | "load"
  | "steady"
  | "cap"
  | "taper"
  | "heat"
  | "resume"
  | "swap";

export type ChargeStage = "idle" | "precharge" | "cc" | "cv" | "full";

export interface PowerState {
  cycle: number; // == index in trace
  phase: PowerPhase;
  stageId: string; // stable kebab-case id (research S0..S10)
  label: string; // short UI label
  description: string;
  activeRegions: string[]; // region ids in the profile's anatomy
  acW: number; // power drawn from adapter (0 when unplugged)
  systemW: number; // CPU+GPU+rest platform draw
  chargeW: number; // >0 charging into battery
  batteryW: number; // >0 battery DIScharging (hybrid supplement)
  batteryPct: number; // 0..100
  chargeStage: ChargeStage;
  cpuW: number;
  gpuW: number;
  fanPct: number; // 0..100
  hybrid: boolean; // true while battery supplements adapter
  stalled: boolean; // true on long stages the UI should dwell on
  cycleCost: number; // dwell weight, >=1
  // The hybrid-power clock; null when not hybrid, absent on the failure walk.
  drainPctPerHour?: number | null;
  minutesToFloor?: number | null;
  // The battery clock: seconds this step stands for and seconds since the
  // first. Null on the plug-in trace, set on hybrid-endurance.
  dtS?: number | null;
  elapsedS?: number | null;
  // What the EC has granted on this step (0 before the handshake is over) and
  // the rate the charger would take with no budget limit. Absent on the
  // failure walk.
  budgetW?: number | null;
  chargeCeilingW?: number | null;
  // Present only on the charging-diagnostics trace: what the owner can read
  // off the machine, and the single reason the charge is below the full rate.
  chargeLimiter?: ChargeLimiter;
  chargeMode?: ChargeMode;
  chargeCapPct?: number;
  packTempC?: number;
  adapterReadout?: string; // the BIOS "AC Adapter" line
  batteryReadout?: string; // the battery status line (BIOS / Windows); names no cause
  failedRegions?: string[]; // drawn in the error colour
}

export type ChargeLimiter =
  | "none"
  | "charge-cap"
  | "taper"
  | "budget"
  | "temperature"
  | "adapter"
  | "full";
export type ChargeMode = "primarily-ac" | "standard";

export interface DiagnosticCheck {
  id: string;
  phase: PowerPhase;
  limiter: ChargeLimiter;
  symptom: string;
  readout: string;
  cause: string;
  action: string;
}

// A playable trace (GET /api/scenarios; POST /api/simulate?scenario=<id>).
export interface TraceScenario {
  id: string;
  title: string;
  kind: "baseline" | "failure" | "what-if";
  summary: string;
  phases: PowerPhase[];
  heroLabel: string;
  checks: DiagnosticCheck[];
  sources: SourceLink[];
  illustrative: string;
}

export type Regime = "adapter-limited" | "within-budget" | "throttled";

export interface Summary {
  adapterW: number;
  peakSystemW: number;
  peakHybridW: number; // max battery supplement
  hybridUsed: boolean;
  endBatteryPct: number;
  regime: Regime;
  minutesTo80Pct: number | null; // illustrative ExpressCharge estimate
  drainPctPerHour?: number | null; // last hybrid state of the trace
  minutesToFloor?: number | null;
  // Only on the hybrid-endurance trace: the clock's answer. The minutes use
  // etaDischarge, the engine's estimate; the ideal figure assumes no loss.
  hybridWhToFloor?: number;
  hybridMinutesToFloor?: number;
  hybridMinutesIdeal?: number;
  throttleScale?: number;
  etaDischarge?: number;
  notes: string[];
}

export interface SimulateResponse {
  profile: LaptopProfile;
  scenario: Scenario;
  adapter: AdapterOption;
  summary: Summary;
  trace: PowerState[];
  traceScenario?: TraceScenario; // on a failure or what-if trace
  // Optional drawing declarations (backend/app/viz.py); plug-in trace only.
  viz?: Viz | null;
  hybridTable?: HybridRow[]; // empty on the failure walk
}

// --- Anatomy ---

export type RegionKind =
  | "board"
  | "power"
  | "battery"
  | "cooling"
  | "memory"
  | "storage"
  | "io"
  | "display"
  | "wireless";

// One part outlined on a photo: polygon vertices in 0–1 photo coordinates.
export interface PhotoHotspot {
  regionId: string;
  points: [number, number][];
}

export interface Photo {
  url: string;
  caption: string;
  credit: string; // ALWAYS rendered by the UI
  hotspots?: PhotoHotspot[] | null;
}

export interface Region {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo?: Photo | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface Anatomy {
  id: string;
  name: string;
  vendor: string;
  platform: string;
  year: number;
  width: number; // 100
  height: number; // 62
  regions: Region[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo; // the interior jpg (/alienware-interior.jpg)
}

// --- Use cases ---

export interface UseCaseStep {
  title: string;
  body: string;
  regionIds: string[]; // resolve against anatomy
}

export interface UseCase {
  id: string;
  title: string;
  summary: string;
  persona: string;
  steps: UseCaseStep[];
  outcome: string;
  sources: SourceLink[];
}

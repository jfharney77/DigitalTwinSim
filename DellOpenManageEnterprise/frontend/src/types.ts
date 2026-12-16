import type { Viz } from "@twinsim/twin-ui";
// Wire types for the OpenManage Enterprise visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "catalog"
  | "console"
  | "inventory"
  | "baseline"
  | "report"
  | "jobs"
  | "config"
  | "group"
  | "idrac"
  | "server"
  | "workload";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ConsoleRegion {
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

export interface ConsoleAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ConsoleRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BaselinePhase =
  | "unmanaged"
  | "discover"
  | "inventory"
  | "catalog"
  | "baseline"
  | "check"
  | "stage"
  | "window"
  | "reinventory"
  | "compliant";

export type ComponentId = "bios" | "idrac" | "nic" | "raid";
export type ReportStatus = "none" | "drift" | "stale" | "compliant";

export interface ComponentInfo {
  id: ComponentId;
  label: string;
  needsHostReboot: boolean;
  baselineVersion: string;
}

export interface ComponentState {
  component: ComponentId;
  installed: string;
  inventoried: string | null;
  staged: string | null;
}

export interface DeviceState {
  id: string;
  name: string;
  group: string;
  hostRegion: string;
  idracRegion: string;
  discovered: boolean;
  power: "serving" | "rebooting";
  bmcRestarting: boolean;
  components: ComponentState[];
  drift: ComponentId[];
  downtimeMinutes: number;
}

export interface BaselineState {
  step: number;
  phase: BaselinePhase;
  label: string;
  description: string;
  activeRegions: string[];
  devices: DeviceState[];
  catalogChosen: boolean;
  baselineDefined: boolean;
  reportStatus: ReportStatus;
  windowOpen: boolean;
  devicesDiscovered: number;
  devicesInventoried: number;
  devicesOutOfBaseline: number | null;
  componentsOutOfBaseline: number | null;
  devicesActuallyDrifted: number | null;
  inventoryCurrent: boolean;
  updatesStaged: number;
  packagesWritten: number;
  plannedReboots: number;
  unplannedReboots: number;
  serversServing: number;
  elapsedMinutes: number;
  cycleCost: number;
}

export interface BaselineInfo {
  name: string;
  catalog: string;
  groups: string[];
  components: ComponentInfo[];
}

export interface BaselineResponse {
  trace: BaselineState[];
  baseline: BaselineInfo;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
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

// --- maintenance-window planner (POST /api/plan; backend app/windows.py) ---

export type PlanFleet = "today" | "seeded48";

export interface PlanRequest {
  fleet: PlanFleet;
  loads: { group: string; utilization: number }[];
  ceiling: number;
  windowMinutes: number;
  maxDown: number | null;
}

export interface PlanServer {
  id: string;
  group: string;
  updates: number;
  minutes: number;
}

export interface GroupPlan {
  group: string;
  servers: number;
  utilization: number | null;
  downAllowed: number;
  lanes: PlanServer[][];
  makespan: number;
  lowerBound: number;
  windows: PlanServer[][][];
  blocked: string | null;
}

export interface Plan {
  fleet: PlanFleet;
  windowMinutes: number;
  ceiling: number;
  lockstepMinutes: number;
  lockstepWaves: number[];
  independentMinutes: number;
  independentLowerBound: number;
  windowsNeeded: number | null;
  groups: GroupPlan[];
  ruleNote: string;
}

export interface StalenessRow {
  hours: number;
  misreported: number;
  rightTogether: number;
  rightSpread: number;
  meanHoursToSee: number;
}

export interface Staleness {
  servers: number;
  daysBetweenChanges: number;
  inventoryMinutes: number;
  weight: number;
  selected: StalenessRow;
  table: StalenessRow[];
  bestHours: number;
  bestByWeight: { weight: number; hours: number }[];
  assumptionNote: string;
  scheduleNote: string;
}

export interface StalenessRequest {
  n: number;
  daysBetweenChanges: number;
  c: number;
  w: number;
  hours: number;
  level: number;
}

export interface CanarySize {
  size: number;
  contains: number;
  detection: number;
}

export interface CanaryCell {
  affected: boolean;
  inCanary: boolean;
  variant: number | null;
  inVariantCanary: boolean;
}

export interface Canary {
  fleet: number;
  affected: number;
  size: number;
  soakDays: number;
  meanDaysToShow: number;
  contains: number;
  shows: number;
  detection: number;
  detectionIndependent: number;
  serversAfterCanary: number;
  affectedExposedIfMissed: number;
  daysAdded: number;
  table: CanarySize[];
  byVariant: {
    variants: number;
    randomContains: number;
    randomDetection: number;
    stratifiedContains: number;
    stratifiedDetection: number;
  } | null;
  cells: CanaryCell[];
  placementNote: string;
  soakNote: string;
  timingNote: string;
  procedureNote: string;
  variantNote: string;
  exampleNote: string;
}

export interface CanaryRequest {
  fleet: number;
  affected: number;
  size: number;
  soakDays: number;
  meanDaysToShow: number;
  variants: number;
  draw: number;
  level: number;
}

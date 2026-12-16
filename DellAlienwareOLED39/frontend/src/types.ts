import type { Viz } from "@twinsim/twin-ui";
// Wire types for the AW3926QW visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "pixels"
  | "drive"
  | "tcon"
  | "care"
  | "scaler"
  | "input"
  | "hub"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PanelRegion {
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

export interface MonitorAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PanelRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SessionPhase =
  | "off"
  | "dark"
  | "bright"
  | "fast"
  | "hud"
  | "standby"
  | "compensate";

export type Mode = "off" | "5k-165" | "fhd-330";

export interface SessionState {
  step: number;
  phase: SessionPhase;
  label: string;
  description: string;
  activeRegions: string[];
  mode: Mode;
  refreshHz: number;
  addressedPixels: number;
  emittersPerAddressedPixel: number;
  pixelRateMpps: number;
  backlightWatts: number;
  emissionWatts: number;
  electronicsWatts: number;
  panelWatts: number;
  requestedAverageNits: number;
  averageNits: number;
  requestedPeakNits: number;
  peakNits: number;
  limiterCeilingNits: number;
  limiterActive: boolean;
  // Keyed by pixel-zone region id (px-r1c1 ...).
  zoneNits: Record<string, number>;
  zoneWear: Record<string, number>;
  leadZone: string | null;
  uncompensatedSpread: number;
  pixelShiftActive: boolean;
  compensationRunning: boolean;
  compensationCycles: number;
  // DCI-143: the aging model's judgement (the nit-hour ledger stays).
  zoneDamage: Record<string, number>;
  zoneHeadroomLeft: Record<string, number>;
  zoneDeficit: Record<string, number>;
  visibleBurnIn: boolean;
  yearsToLimit: number | null;
  emissionWh: number;
  wallWh: number;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface LimiterPoint {
  windowPercent: number;
  ceilingNits: number;
  basis: string;
}

export interface SessionResponse {
  trace: SessionState[];
  viz?: Viz | null;
  physicalPixels: number;
  peakNits: number;
  fullFieldNits: number;
  wattsPerAverageNit: number;
  electronicsFloorWatts: number;
  wearBudgetNitHours: number;
  limiter: LimiterPoint[];
  // Leveled landing prose for the session page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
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

// DCI-143: GET /api/aging, the years-of-hud scenario and the model's tables.
export interface AgingZoneStep {
  step: number;
  years: number;
  label: string;
  event: "start" | "year" | "limit" | "visible";
  zoneNits: Record<string, number>;
  zoneDamage: Record<string, number>;
  zoneHeadroomLeft: Record<string, number>;
  zoneDeficit: Record<string, number>;
  zoneDrive: Record<string, number>;
  zoneLedgerFraction: Record<string, number>;
  visibleBurnIn: boolean;
  firstLimitZone: string | null;
  cycleCost: number;
}

// TI-008: the power cut after each session, so compensation never runs.
export interface AgingPowerStripStep extends Omit<AgingZoneStep, "event"> {
  event: "start" | "month" | "visible" | "visible-shift" | "restored";
  months: number;
  compensated: boolean;
}

export interface AgingCurvePoint {
  years: number;
  deficitCompensated: number;
  deficitUncompensated: number;
}

export interface AgingPowerStrip {
  id: string;
  title: string;
  monthsToVisible: number;
  monthsToVisibleWithShift: number;
  soonerRatio: number;
  soonerRatioWithShift: number;
  soonerRatioMin: number;
  visibleDeficit: number;
  steps: AgingPowerStripStep[];
  curve: AgingCurvePoint[];
  summary: string;
  dellBehaviour: string;
}

export interface AgingLifeRow {
  nits: number;
  linearHours: number;
  hoursN15: number;
  hoursN17: number;
  hoursN19: number;
}

export interface AgingResponse {
  id: string;
  title: string;
  hoursPerDay: number;
  hudZone: string;
  hudNits: number;
  sceneNits: number;
  panelC: number;
  hudSceneRatio: number;
  linearHudSceneRatio: number;
  hudYearsToLimit: number;
  hudYearsToVisible: number;
  hudYearsToVisibleWithShift: number;
  sceneYearsToLimit: number;
  linearHudYears: number;
  postLimitHours: number;
  compensationCost: number;
  warmLifeFactor: number;
  tandemFactor: number;
  steps: AgingZoneStep[];
  lifeTable: AgingLifeRow[];
  sweep: { param: string; value: number; hudSceneRatio: number; hudYearsToLimit: number; hudYearsToVisible: number; warmLifeFactor: number }[];
  params: { name: string; value: number; low: number; high: number; unit: string; source: string }[];
  leftOut: string[];
  summary: string;
  powerStrip: AgingPowerStrip;
}

// DCI-259: GET /api/office
export interface OfficeDay {
  theme: "light" | "dark";
  askedNits: number;
  peakNits: number;
  limiterCeilingNits: number;
  limiterActive: boolean;
  averageNits: number;
  emissionWatts: number;
  panelWatts: number;
  kwhPerYear: number;
  nitHoursPerDay: number;
  yearsToBudget: number;
  patches: { label: string; fraction: number; nits: number }[];
}

export interface OfficeResponse {
  title: string;
  pageNits: number;
  pagePercent: number;
  hoursPerDay: number;
  daysPerYear: number;
  electronicsWatts: number;
  wearBudgetNitHours: number;
  light: OfficeDay;
  dark: OfficeDay;
  limitedLight: OfficeDay;
  wattsSaved: number;
  kwhSavedPerYear: number;
  wearRatio: number;
  agingRatio: number;
  assumptions: string[];
}

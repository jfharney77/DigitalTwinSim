import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro Dual Monitor Arm (MDA20) twin. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case to
// camelCase.

export type RegionKind =
  | "desk"
  | "clamp"
  | "post"
  | "arm"
  | "tension"
  | "spring"
  | "head"
  | "plate"
  | "monitor";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ArmRegion {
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

export interface ArmAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ArmRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ArmPhase =
  | "clamped"
  | "mount"
  | "tension"
  | "swing"
  | "second"
  | "reach"
  | "swap"
  | "retension"
  | "limit"
  | "refused";

export type Drift = "empty" | "holds" | "rises" | "sinks";
export type FigureStatus = "read" | "quoted" | "estimate";
export type Verdict = "fits" | "fits-by-one-limit" | "unknown" | "out";

export interface TorquePoint {
  thetaDeg: number;
  weightNm: number;
  springNm: number;
}

export interface ArmLoad {
  id: "left" | "right";
  label: string;
  monitor: string | null;
  massKg: number;
  // The mass the tension setting cancels, and the setting as 0..1.
  settingKg: number;
  setting: number;
  anchorOffset: number;
  thetaDeg: number;
  reachM: number;
  weightTorqueNm: number;
  springTorqueNm: number;
  // Spring minus weight; positive lifts.
  netTorqueNm: number;
  holdBandKg: number;
  drift: Drift;
  curve: TorquePoint[];
}

export interface FitCheck {
  id: "size" | "vesa" | "weight";
  passes: boolean | null;
  text: string;
}

export interface FitRow {
  model: string;
  twin: string;
  diagonalIn: number | null;
  panelKg: number;
  vesa: string;
  verdict: Verdict;
  checks: FitCheck[];
  sizeLimitsDisagree: boolean;
  sourceUrl: string;
  readOn: string;
  printed: string;
  kgConverted: boolean;
}

export interface ArmState {
  step: number;
  phase: ArmPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The arm the side elevation draws at this step.
  focus: "left" | "right";
  arms: ArmLoad[];
  monitorsMounted: number;
  monitorsHolding: number;
  monitorsDrifting: number;
  settled: boolean;
  poleMomentNm: number;
  monitorMomentNm: number;
  armMomentNm: number;
  clampForceN: number;
  deskMm: number;
  offered: FitRow | null;
  elapsedMs: number;
  cycleCost: number;
}

export interface FigureRow {
  id: string;
  label: string;
  value: string;
  status: FigureStatus;
  source: string;
  printed: string;
}

export interface Bound {
  id: string;
  label: string;
  value: string;
  formula: string;
}

export interface MountResponse {
  trace: ArmState[];
  viz?: Viz | null;
  loadMinKg: number;
  loadMaxKg: number;
  swingDeg: number;
  figures: FigureRow[];
  bounds: Bound[];
  fits: FitRow[];
  mechanismNote: string;
  deskNote: string;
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

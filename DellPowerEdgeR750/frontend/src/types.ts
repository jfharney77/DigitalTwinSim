import type { LivePicture, Viz } from "@twinsim/twin-ui";
// Wire types, mirroring the pydantic models in twinkit/poweredge.py, which
// serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "expansion"
  | "management"
  | "board";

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

export interface ChassisRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo: Photo | null;
  // Optional depth for the isometric view, in map units.
  z?: number | null;
  height?: number | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface ChassisAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChassisRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Dell's own pictures, loaded from Dell's site and never copied.
  livePictures: LivePicture[];
}

export interface LedgerRow {
  label: string;
  value: number;
  note: string;
}

export interface Ledger {
  title: string;
  unit: string;
  rows: LedgerRow[];
  totalLabel: string;
  total: number;
  basis: "arithmetic" | "illustrative";
}

// The seven phases of a power-on, then this machine's own act.
export type PowerPhase = string;

export interface PowerOnState {
  step: number;
  phase: PowerPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  ledger: Ledger | null;
}

export interface PowerOnResponse {
  intro: string;
  actPhase: string;
  actTitle: string;
  trace: PowerOnState[];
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

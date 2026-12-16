import type { Viz } from "@twinsim/twin-ui";
// Wire types for the C6600 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "compute"
  | "management"
  | "network"
  | "storage"
  | "cooling"
  | "power"
  | "distribution"
  | "chassis";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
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
}

export type PowerOnPhase =
  | "off"
  | "standby"
  | "first"
  | "staggered"
  | "running"
  | "fault"
  | "service"
  | "rejoin"
  | "steady"
  | "supply-fault"
  | "supply-restored"
  | "board-fault"
  | "board-service"
  | "board-restored";

// What one sled is doing; each sled has its own value on every step.
export type SledPhase = "off" | "standby" | "post" | "os" | "failed" | "removed";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Sled 1 first. The four differ on most steps.
  sledPhases: SledPhase[];
  sledWatts: number[];
  plantWatts: number;
  powerWatts: number;
  fanPercent: number;
  // Each sled's own request (0 when off or removed), the winner (lowest
  // number on a tie) and the fan watts without it.
  fanRequests: number[];
  fanWinner: number | null;
  fanWattsWithoutWinner: number;
  // The four fans' draw now, and one supply's rating (both illustrative).
  fanWatts: number;
  supplyWatts: number;
  // Wall draw as a percentage of one supply (illustrative rating).
  supplyLoadPercent: number;
  psusOnline: number;
  bmcsUp: number;
  sledsInOs: number;
  // Both exist to be zero.
  sharedBeyondPlant: number;
  neighboursDisturbed: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Failure scenarios only; the default trace carries neither.
  failedRegions?: string[];
  serversDownForOneRepair?: number;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  serversDownForOneRepair: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the landing page (backend/app/anatomy.py).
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

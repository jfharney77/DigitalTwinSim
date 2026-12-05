import type { Viz } from "@twinsim/twin-ui";
// Wire types for the thin-client visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "display"
  | "input"
  | "os"
  | "soc"
  | "flash"
  | "trust"
  | "link"
  | "wms"
  | "identity"
  | "broker"
  | "gateway"
  | "desktop"
  | "host"
  | "userdata";

export type Zone = "endpoint" | "network" | "control" | "datacentre";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StackRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the link the region is on; the renderer outlines each
  // zone from this field.
  zone: Zone;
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

export interface StackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SessionPhase =
  | "off"
  | "boot"
  | "checkin"
  | "signin"
  | "connect"
  | "work"
  | "drop"
  | "resume"
  | "powerloss"
  | "empty";

export type SessionStatus = "none" | "active" | "disconnected";

export interface SessionState {
  step: number;
  phase: SessionPhase;
  label: string;
  description: string;
  activeRegions: string[];
  devicePowered: boolean;
  linkUp: boolean;
  sessionStatus: SessionStatus;
  // The hero counter: zero on every step.
  userDataOnDeviceMb: number;
  sessionDataMb: number;
  filesSaved: number;
  unsavedKeystrokesHeld: number;
  deviceConfigKb: number;
  framesInRamMb: number;
  pixelsDownMbps: number;
  inputUpKbps: number;
  roundTripMs: number;
  workPausedSeconds: number;
  cycleCost: number;
}

export interface SessionResponse {
  trace: SessionState[];
  deviceConfigKb: number;
  // Leveled landing prose for the session page (backend/app/anatomy.py).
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

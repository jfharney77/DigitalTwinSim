import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Thunderbolt 5 dock visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "host"
  | "cable"
  | "pd"
  | "router"
  | "power"
  | "adapter"
  | "display"
  | "usb"
  | "downstream"
  | "network"
  | "management"
  | "cooling";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DockRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the picture the region is on: "host", "cable", "dock" or
  // "wall". The renderer outlines the dock from this field.
  zone: string;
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

export interface DockAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DockRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DockPhase =
  | "idle"
  | "attach"
  | "vsafe"
  | "contract"
  | "link"
  | "tunnels"
  | "displays"
  | "network"
  | "steady";

export type PdMode = "none" | "default-5v" | "spr" | "epr" | "dell-extended";

export interface DockState {
  step: number;
  phase: DockPhase;
  label: string;
  description: string;
  activeRegions: string[];
  cablesToHost: number;
  pdMode: PdMode;
  // null where the figure is not published (Dell's step beyond 240 W).
  contractVolts: number | null;
  contractAmps: number | null;
  contractWatts: number;
  adapterWatts: number;
  hostWatts: number;
  downstreamWatts: number;
  dockWatts: number;
  linkDownGbps: number;
  linkUpGbps: number;
  bandwidthBoost: boolean;
  displayGbps: number;
  usbGbps: number;
  pcieGbps: number;
  ethernetGbps: number;
  tunnelledGbps: number;
  upstreamGbps: number;
  displaysLit: number;
  ethernetMbps: number;
  elapsedMs: number;
  cycleCost: number;
  // WD25 only (DCI-202): absent from the Thunderbolt dock's answer.
  dpLanes?: number;
  streamGbps?: number;
  streamBudgetGbps?: number;
  refused?: string;
}

export interface DisplayFitRow {
  screens: number;
  mode: string;
  timing: string;
  dsc: boolean;
  pixelClockMhz: number;
  needGbps: number;
  fitsTwoLanes: boolean;
  fitsFourLanes: boolean;
  dell: string;
}

export interface HostContract {
  host: string;
  label: string;
  pdMode: PdMode;
  contractVolts: number | null;
  contractAmps: number | null;
  contractWatts: number;
  demandWatts: number;
  deliveredWatts: number;
  shortfallWatts: number;
  adapterWatts: number;
  basis: string;
}

export interface DockResponse {
  trace: DockState[];
  viz?: Viz | null;
  adapterRatingWatts: number;
  downstreamBudgetWatts: number;
  contracts: HostContract[];
  // Leveled landing prose for the plug-in page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // WD25 only.
  modes?: DisplayFitRow[];
  streamBudgetGbps?: number;
  dscRatio?: number;
  notes?: string[];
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

// GET /api/drive-budget (backend/app/drive.py).
export interface ScreenPreview {
  screens: number;
  linkMode: "symmetric" | "boost";
  linkDownGbps: number;
  linkUpGbps: number;
  displayGbps: number;
  usbGbps: number;
  ethernetGbps: number;
  ceilingGbps: number;
}

export interface DriveBudget {
  pcieLimitGbps: number;
  streamGbps: number;
  screens: ScreenPreview[];
  steps: {
    step: number;
    ceilingGbps: number;
    downFreeGbps: number;
    upFreeGbps: number;
  }[];
  orderNote: string;
  streamNote: string;
  reserveNote: string;
  priceNote: string;
}

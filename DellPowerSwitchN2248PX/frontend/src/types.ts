import type { Viz } from "@twinsim/twin-ui";
// Wire types for the N2248PX-ON closet visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "outlet"
  | "supply"
  | "dcin"
  | "cooling"
  | "poe"
  | "ports"
  | "uplink"
  | "pd";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface SwitchRegion {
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

export interface OpenQuestion {
  title: string;
  detail: string;
}

export interface SwitchAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: SwitchRegion[];
  stats: Stat[];
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type OutletPhase =
  | "off"
  | "boot"
  | "plug"
  | "second-supply"
  | "high-line"
  | "fill"
  | "supply-lost"
  | "restored";

export type PortState = "empty" | "off" | "powered" | "denied" | "shed";

export interface OutletState {
  step: number;
  phase: OutletPhase;
  label: string;
  description: string;
  activeRegions: string[];
  lineVoltage: number;
  line: "low" | "high";
  suppliesInstalled: number;
  switchOn: boolean;
  supplyOutputW: number;
  switchDrawW: number;
  poeBudgetW: number;
  poeReservedW: number;
  poeDemandW: number;
  poeDrawnW: number;
  headroomW: number;
  shortfallW: number;
  reservedOverBudgetW: number;
  devicesConnected: number;
  portsPowered: number;
  portsDenied: number;
  portsShed: number;
  shedOrder: number[];
  shedW: number;
  camerasPowered: number;
  apsPowered: number;
  portStates: PortState[];
  elapsedSeconds: number;
  cycleCost: number;
}

export interface BudgetRow {
  internalSupplies: number;
  line: string;
  lineRange: string;
  shelf: string;
  shelfSupplies: number;
  dellW: number;
  provenance: string;
  readToday: boolean;
  arithmetic: string;
  computedW: number;
  turnOn: string;
}

export interface BuysRow {
  internalSupplies: number;
  line: string;
  lineRange: string;
  budgetW: number;
  type3Alone: number;
  type2Alone: number;
  bothHalvesFit: boolean;
  bothShortW: number;
  dellTurnOn: string;
}

export interface DeviceAssumption {
  id: string;
  name: string;
  portType: number;
  poeClass: number;
  priority: string;
  classReserveW: number;
  askW: number;
  drawW: number;
}

export interface PortInfo {
  number: number;
  portType: number;
  maxW: number;
}

export interface Arithmetic {
  scenarioId: string;
  mode: "class" | "lldp";
  type2Ports: number;
  type3Ports: number;
  type2W: number;
  type3W: number;
  portSumW: number;
  ownDrawW: number;
  totalPoeBudgetW: number;
  maxDrawW: number;
  maxDrawComputedW: number;
  maxBtuPerHour: number;
  maxBtuComputed: number;
  psuLowW: number;
  psuHighW: number;
  statedFactor: number;
  reproducingFactor: number;
  statedLowTwoW: number;
  guardAboveW: number;
  guardAtMostW: number;
  budgetTable: BudgetRow[];
  buys: BuysRow[];
  devices: DeviceAssumption[];
  ports: PortInfo[];
  priceCad: number;
  priceDate: string;
  priceNote: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  portsPoweredOnOneLowSupply: number;
  portsShedAtSupplyLoss: number;
}

export interface OutletResponse {
  trace: OutletState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
  scenario: string | null;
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

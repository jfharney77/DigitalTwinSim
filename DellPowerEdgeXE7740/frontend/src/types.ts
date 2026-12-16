import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE7740 twin. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case to camelCase.

export type RegionKind =
  | "gpu"
  | "compute"
  | "memory"
  | "network"
  | "storage"
  | "cooling"
  | "power"
  | "management";

export type PopulationId = "dw" | "sw";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo: Photo | null;
  // The processor a slot (or the processor itself) is attached to.
  processor: 0 | 1 | null;
}

export interface JobPlacement {
  cards: number;
  slots: number[];
  samePairs: number;
  crossPairs: number;
  dellSlots: number[];
  dellSamePairs: number;
  dellCrossPairs: number;
}

export interface Wiring {
  caption: string;
  unknown: string;
  populations: {
    population: PopulationId;
    samePairs: number;
    crossPairs: number;
    jobs: JobPlacement[];
  }[];
}

export interface ZoneBox {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

// One way of filling the GPU cage. `regions` replaces every region of kind
// "gpu" on the map; nothing else changes.
export interface Population {
  id: PopulationId;
  name: string;
  cardCount: number;
  slotsPerCard: number;
  cardCapWatts: number;
  exampleCard: string;
  maxInletC: number;
  regions: ServerRegion[];
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  zones: ZoneBox[];
  populations: Population[];
  wiring: Wiring | null;
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "empty"
  | "populate"
  | "poweron"
  | "load"
  | "derate"
  | "psufail"
  | "swap"
  | "reload"
  | "rederate"
  | "refail";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  failedRegions: string[];
  cycleCost: number;
  population: PopulationId;
  cards: number;
  cardCapWatts: number;
  slotsCovered: number;
  maxInletC: number;
  powered: boolean;
  lineVolts: number;
  psuWatts: number;
  deratingPerPsuWatts: number;
  psusLive: number;
  installedCapacityWatts: number;
  capacityLostToLineWatts: number;
  accelWatts: number;
  gpuFanWatts: number;
  baseboardWatts: number;
  nicWatts: number;
  gpuZoneLoadWatts: number;
  gpuZonePsusLive: number;
  gpuZoneCapacityWatts: number;
  gpuZoneGuaranteedWatts: number;
  gpuZoneHeadroomWatts: number;
  gridRedundant: boolean;
  gpuZonePsusNeeded: number;
  cpuWatts: number;
  cpuZoneGuaranteedWatts: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose (backend/app/anatomy.py).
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

// The map with a given population in the cage: every non-GPU region as
// served, plus that population's cage. The swap is data; the renderer draws
// whatever regions it is given.
export function withPopulation(
  anatomy: ServerAnatomy,
  id: PopulationId,
): ServerAnatomy {
  const population = anatomy.populations.find((p) => p.id === id);
  if (!population) return anatomy;
  return {
    ...anatomy,
    regions: [
      ...anatomy.regions.filter((r) => r.kind !== "gpu"),
      ...population.regions,
    ],
  };
}

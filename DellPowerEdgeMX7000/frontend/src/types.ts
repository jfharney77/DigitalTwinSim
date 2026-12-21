import type { Viz } from "@twinsim/twin-ui";
// Wire types for the MX7000 narrative twin. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "profile"
  | "compute"
  | "mezzanine"
  | "fabric"
  | "distribution"
  | "storagefabric"
  | "external"
  | "management"
  | "pool"
  | "cooling"
  | "power";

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

export type ReplacePhase =
  | "attached"
  | "fault"
  | "pulled"
  | "inserted"
  | "inventory"
  | "deploy"
  | "fabric"
  | "boot"
  | "steady"
  // Scenario test-by-swapping only.
  | "borrowed"
  | "moved"
  | "tested"
  | "returned"
  | "redeploy"
  | "restored"
  | "replacing";

// What the sled in one slot is doing; each slot has its own value per step.
export type SlotState =
  | "running"
  | "failed"
  | "empty"
  | "standby"
  | "deploying"
  | "post"
  | "booting";

export interface ReplaceState {
  step: number;
  phase: ReplacePhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Slot 1 first.
  slotStates: SlotState[];
  // Service tag of the hardware in each slot; null when the slot is empty.
  sledTags: (string | null)[];
  // MACs and WWPNs each slot presents to the fabrics; empty when links are down.
  slotIdentities: string[][];
  profilesAttached: number;
  identitiesReserved: number;
  // All three exist to be zero.
  identitiesChanged: number;
  settingsReEntered: number;
  neighboursDisturbed: number;
  handsOnActions: number;
  sledsRunning: number;
  fabricLogins: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on the test-by-swapping trace.
  sledInHand?: string | null;
  volumesServed?: number[];
  workloadsRunning?: number;
  sledsWearingAnotherIdentity?: number;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
}

export interface ReplaceResponse {
  trace: ReplaceState[];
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

// GET /api/addresses (DCI-306, backend/app/addresses.py): what each slot
// holds and what each sled's own cards carry. Beside the trace, never in it.
export interface AddressesResponse {
  reserved: string[][];
  roles: string[];
  factory: Record<string, string[]>;
  profileOnSled: Record<string, boolean[][]>;
  illustrative: boolean;
}

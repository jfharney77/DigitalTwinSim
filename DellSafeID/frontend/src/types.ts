import type { Viz } from "@twinsim/twin-ui";
// Wire types for the SafeID with ControlVault visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "application"
  | "os"
  | "hostmemory"
  | "hostdrive"
  | "tpm"
  | "link"
  | "processor"
  | "firmware"
  | "securestore"
  | "fingerprint"
  | "smartcard"
  | "nfc";

export type Zone = "host" | "tpm" | "boundary" | "vault";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface VaultRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the boundary the region is on. The renderer outlines the
  // host and the chip from this field.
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

export interface SafeIdAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: VaultRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SignInPhase =
  | "idle"
  | "enrol"
  | "store"
  | "capture"
  | "match"
  | "assert"
  | "compromise"
  | "limits"
  | "aftermath";

export type HoldingClass = "credential" | "reference" | "session";

export interface Holding {
  id: string;
  label: string;
  regionId: string;
  sizeBytes: number;
  klass: HoldingClass;
}

export interface Crossing {
  direction: "to-vault" | "to-host";
  label: string;
  sizeBytes: number;
  klass: "command" | "reference" | "credential";
}

export interface SignInState {
  step: number;
  phase: SignInPhase;
  label: string;
  description: string;
  activeRegions: string[];
  holdings: Holding[];
  crossings: Crossing[];
  // The hero counter: computed by the backend from the holdings and the
  // map's zones. Exists to be 0.
  credentialBytesOnHost: number;
  credentialBytesCrossedToHost: number;
  credentialBytesInVault: number;
  credentialBytesInTpm: number;
  referenceBytesOnHost: number;
  sessionBytesOnHost: number;
  templatesEnrolled: number;
  handlesOnHost: number;
  matchResult: "none" | "match";
  signedIn: boolean;
  hostCompromised: boolean;
  malwareReadGb: number;
  credentialBytesFound: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface DesignRow {
  id: string;
  label: string;
  templateRegion: string;
  matcherRegion: string;
  credentialBytesOnHost: number;
  basis: string;
}

export interface SignInResponse {
  trace: SignInState[];
  viz?: Viz | null;
  designs: DesignRow[];
  hostMemoryGb: number;
  hostDriveGb: number;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

// The retirement planner (backend/app/retire.py).
export type SourceState = "read" | "reading" | "excerpt";

export interface RetireEffect {
  holdingId: string;
  state: SourceState;
  basis: string;
}

export interface RetireAction {
  id: string;
  label: string;
  summary: string;
  removes: RetireEffect[];
  leaves: string;
  leavesState: SourceState;
}

export interface RetireKept {
  holdingId: string;
  removableBy: string[];
  reason: string;
  state: SourceState;
}

export interface RetireResponse {
  actions: RetireAction[];
  applied: string[];
  start: Holding[];
  remaining: Holding[];
  kept: RetireKept[];
  credentialBytesRemaining: number;
  userCredentialBytes: number;
  factoryKeyBytes: number;
  sessionBytesRemaining: number;
  credentialBytesOnHost: number;
  implant: {
    label: string;
    regionId: string;
    removableBy: string[];
    note: string;
    state: SourceState;
    fixedVersions: string;
  };
  order: { actionId: string | null; title: string; why: string; state: SourceState }[];
  intro: string;
  orderNote: string;
  sources: SourceLink[];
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

// --- fingers, tries and the false-accept budget (backend/app/biometrics_panel.py) ---

export interface FleetCase {
  id: string;
  label: string;
  frrGood: number;
  frrBad: number;
  badDay: number;
  averageFrr: number;
  firstTryFailures: number;
  fallbacksClustered: number;
  fallbacksIndependent: number;
  ratio: number;
}

export interface PinRow {
  digits: number;
  tries: number;
  probability: number;
  oneIn: number;
}

export interface BiometricsResponse {
  sensors: { id: string; label: string; definition: string; farLimit: number; frrLimit: number }[];
  defaultSensor: string;
  defaultFingers: number;
  defaultTries: number;
  maxFingers: number;
  maxTries: number;
  impostor: { sensor: string; fingers: number; tries: number; probability: number; oneIn: number }[];
  pins: PinRow[];
  tpmLockFailures: number;
  tpmForgetMinutes: number;
  pinChallengeAfter: number;
  tpmBurst: PinRow;
  users: number;
  signinsPerDay: number;
  fleet: FleetCase[];
  finding: string;
  floor: string;
  lockout: string;
  fleetNote: string;
  sources: { label: string; url: string; supports: string }[];
}

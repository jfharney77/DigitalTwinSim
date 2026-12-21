import type { Viz } from "@twinsim/twin-ui";
// Wire types for the SafeBIOS visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "os"
  | "agent"
  | "record"
  | "capture"
  | "firmware"
  | "selfcheck"
  | "me"
  | "link"
  | "reference"
  | "verifier"
  | "console";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface TrustRegion {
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

export interface TrustMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: TrustRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type VerifyPhase =
  | "idle"
  | "measure"
  | "send"
  | "compare"
  | "verdict"
  | "tamper"
  | "selfreport"
  | "offline"
  | "remeasure"
  | "mismatch"
  | "capture"
  | "notify";

export interface VerifyState {
  step: number;
  phase: VerifyPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Ground truth: bytes of the modelled image that differ from Dell's release.
  tamperedBytes: number;
  // What the firmware says about itself.
  localSelfReport: "healthy" | "unhealthy";
  measuredDigest: string;
  referenceDigest: string;
  offHostVerdict: "none" | "pass" | "fail";
  verdictDecidedBy: string | null;
  resultCode: number | null;
  verdictAgeMinutes: number;
  measurementsSent: number;
  verdictsIssued: number;
  // Verdicts decided by anything on the device. Exists to be zero.
  verdictsDecidedOnHost: number;
  imagesCaptured: number;
  consoleAlerts: number;
  undetectedTamperMinutes: number;
  elapsedMinutes: number;
  cycleCost: number;
}

export interface VerifyResponse {
  trace: VerifyState[];
  // Present only for ?scenario=offline-laptop (DCI-155).
  scenario?: string;
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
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

// GET /api/scenarios (backend/app/scenarios.py).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

// The blind window (DCI-155, backend/app/window.py).
export interface WindowSummary {
  intervalH: number;
  bootsPerDay: number;
  offlineShare: number;
  meanH: number;
  p95H: number;
  p99H: number;
  checksPerDevicePerDay: number;
}

export interface WindowAnswer {
  summary: WindowSummary;
  traceWorstCaseH: number;
  meanByIntervalH: number[];
  documented: Record<string, string>;
  note: string;
}

// The design comparison (TI-089, backend/app/challenge.py).
export interface ChallengeOutcome {
  attacker: string;
  attackerName: string;
  sentDigest: string;
  verdict: "pass" | "fail";
  differingBytes: number;
  falsePasses: number;
  verdictsDecidedOnHost: number;
  why: string;
}

export interface ChallengeDesign {
  id: string;
  name: string;
  summary: string;
  outcomes: ChallengeOutcome[];
  falsePasses: number;
}

export interface ChallengeAnswer {
  title: string;
  assumption: string;
  designs: ChallengeDesign[];
  sources: { text: string; howRead: string; url: string }[];
  reachRegionIds: string[];
}

// The hash drawn on the map (DCI-336, backend/app/evidence.py).
export interface BlockChange {
  name: string;
  size: number;
  changed: number[];
}

export interface StepEvidence {
  step: number;
  phase: VerifyPhase;
  blockChanges: BlockChange[];
  imageBytes: number;
  bytesChanged: number;
  measuredDigestFull: string;
  referenceDigestFull: string;
  digestCells: number;
  digestBits: number;
  digestCellsDiffering: number;
  digestBitsDiffering: number;
}

export interface EvidenceResponse {
  steps: StepEvidence[];
  note: string;
}

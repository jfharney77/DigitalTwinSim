import type { Viz } from "@twinsim/twin-ui";
// Wire types for the SmartFabric Manager visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "blueprint"
  | "intent"
  | "derive"
  | "validate"
  | "deploy"
  | "monitor"
  | "integration"
  | "mgmtnet"
  | "spine"
  | "leaf"
  | "endpoint";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface BlueprintLink {
  id: string;
  leaf: string;
  leafPort: string;
  spine: string;
  spinePort: string;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  links: BlueprintLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type IntentPhase =
  | "racked"
  | "blueprint"
  | "intent"
  | "derive"
  | "discover"
  | "validate"
  | "recable"
  | "revalidate"
  | "deploy"
  | "fabric"
  | "operate";

export type LinkStatus = "unread" | "match" | "mismatch";
export type ValidationStatus = "not-run" | "failed" | "stale" | "passed";

export interface SwitchState {
  id: string;
  name: string;
  role: "spine" | "leaf";
  discovered: boolean;
  linesDerived: number;
  linesPushed: number;
  linesTyped: number;
  configured: boolean;
}

export interface LinkState {
  id: string;
  leaf: string;
  leafPort: string;
  blueprintSpine: string;
  blueprintPort: string;
  cabledSpine: string;
  cabledPort: string;
  observedSpine: string | null;
  observedPort: string | null;
  status: LinkStatus;
  configured: boolean;
  carrying: boolean;
}

export interface IntentState {
  step: number;
  phase: IntentPhase;
  label: string;
  description: string;
  activeRegions: string[];
  switches: SwitchState[];
  links: LinkState[];
  blueprintChosen: boolean;
  intentDeclared: boolean;
  operatorInputs: number;
  configLinesDerived: number;
  configLinesPushed: number;
  switchesDiscovered: number;
  switchesConfigured: number;
  switchesConfiguredByHand: number;
  validationStatus: ValidationStatus;
  linksMatching: number | null;
  linksMismatched: number | null;
  linksActuallyMiscabled: number;
  deployAllowed: boolean;
  linksCarryingTraffic: number;
  miscabledLinksCarryingTraffic: number;
  cablesMovedByHand: number;
  leavesOneFailureFromIsolation: number;
  elapsedMinutes: number;
  cycleCost: number;
  recablingPlan: RecablingPlan | null;
}

// DCI-159: the recabling plan, on the recable step only (backend app/recable.py).
export interface RecableMove {
  action: "unplug" | "plug" | "remove";
  port: string;
  leaf: string;
  cable: string;
  note: string | null;
  endsOut: number;
  leavesWithNoUplink: string[];
  leavesOneSpineFromIsolation: string[];
}

export interface RecableStart {
  cycle: string[];
  start: string;
  worstDarkLeaves: number;
  oneSpineActions: number;
  avoidsDarkLeaf: boolean;
  startsThatDarkenALeaf: string[];
}

export interface RecablingPlan {
  misplacedEnds: number;
  cycles: string[][];
  chains: string[][];
  cableMoves: number;
  swaps: number;
  starts: RecableStart[];
  moves: RecableMove[];
  procedure: string;
}

// TI-053: a line typed on a switch after the build (backend app/drift.py).
export type DriftPolicy = "overwrite" | "adopt" | "flag";
export type PortState = "up" | "flapping" | "shut";

export interface DriftSwitchState {
  id: string;
  name: string;
  role: "spine" | "leaf";
  linesIntent: number;
  linesOnSwitch: number;
  linesPushed: number;
  linesTyped: number;
  intentRevision: number;
  pushHeld: boolean;
}

export interface DriftLine {
  switch: string;
  line: string;
  inIntent: boolean;
  onSwitch: boolean;
  inLastReading: boolean;
  origin: "typed" | "adopted" | "waiting" | "held" | "removed";
  owner: string | null;
  reason: string | null;
}

export interface DriftState {
  step: number;
  phase: string;
  label: string;
  description: string;
  when: string;
  activeRegions: string[];
  switches: DriftSwitchState[];
  links: LinkState[];
  lines: DriftLine[];
  portLink: string;
  portState: PortState;
  linesDrifted: number;
  linesDriftKnown: number;
  switchesConfiguredByHand: number;
  intentRevision: number;
  intentRevisionsLive: number;
  heldSwitches: string[];
  linksCarryingTraffic: number;
  leavesOneFailureFromIsolation: number;
  cycleCost: number;
}

export interface DriftResponse {
  scenario: string;
  policy: DriftPolicy;
  trace: DriftState[];
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  note: string;
  policies: {
    id: DriftPolicy;
    name: string;
    summary: string;
    basis: "dell" | "design";
  }[];
  sources: SourceLink[];
}

export interface IntentInfo {
  name: string;
  blueprint: string;
  values: Stat[];
  configs: Record<string, string[]>;
}

export interface IntentResponse {
  trace: IntentState[];
  viz?: Viz | null;
  intent: IntentInfo;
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

// DCI-351: what the map's reading marks say, leveled (backend app/mapnotes.py).
// Braces in the sentences are placeholders filled per cable or switch.
export interface MapNotes {
  staleTag: string;
  staleDetail: string;
  ghost: string;
  unverified: string;
  notch: string;
  haloKnown: string;
  haloUnknown: string;
  haloPortDown: string;
  hint: string;
}

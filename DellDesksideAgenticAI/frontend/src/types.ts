import type { Viz } from "@twinsim/twin-ui";
// Wire types for the deskside agentic AI visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "workgroup"
  | "queue"
  | "operator"
  | "agent"
  | "policy"
  | "tools"
  | "data"
  | "router"
  | "model"
  | "gpu"
  | "boundary"
  | "cloud";

export type Zone = "people" | "workstation" | "edge" | "outside";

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
  // Which side of the boundary the region is on; the renderer outlines
  // each zone from this field.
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

export type AgentPhase =
  | "idle"
  | "request"
  | "queue"
  | "plan"
  | "read"
  | "refused"
  | "draft"
  | "write"
  | "result"
  | "tally";

export type Decision = "none" | "allow" | "deny";

export interface AgentState {
  step: number;
  phase: AgentPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The two hero counters: zero on every step.
  tokensSentToCloud: number;
  actionsOutsidePolicy: number;
  actionTool: string;
  actionTarget: string;
  decision: Decision;
  actionExecuted: boolean;
  actionsRequested: number;
  actionsAllowed: number;
  actionsRefused: number;
  awaitingOperator: boolean;
  promptTokensRead: number;
  tokensGenerated: number;
  localTokensPerSecond: number;
  tasksAhead: number;
  queueWaitSeconds: number;
  taskSeconds: number;
  filesRead: number;
  filesWritten: number;
  cloudEquivalentUsd: number;
  cycleCost: number;
}

// The cost comparison as arithmetic on the trace (illustrative).
export interface Economics {
  tokensPerTask: number;
  cloudUsdPerMillionTokens: number;
  cloudEquivalentUsdPerTask: number;
  serviceSecondsPerTask: number;
  tasksPerDayCeiling: number;
  cloudEquivalentUsdPerDayAtCeiling: number;
  daysPerTenThousandUsdAtCeiling: number;
  daysPerTenThousandUsdAtOneTenth: number;
}

export interface AgentResponse {
  trace: AgentState[];
  viz?: Viz | null;
  economics: Economics;
  // Leveled landing prose for the task page (backend/app/anatomy.py).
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

// The queue as a function of load (backend/app/capacity.py).
export interface CapacityMode {
  batch: number;
  c: number;
  keepsUp: boolean;
  meanWaitS: number | null;
  meanResponseS: number | null;
  p90ResponseS: number | null;
}

export interface CapacityRow {
  tasksPerHour: number;
  utilisation: number;
  modes: CapacityMode[];
}

export interface CapacityLimit {
  tasksPerPersonHour: number;
  batch: number;
  c: number;
  colleagues: number;
}

export interface CapacityResponse {
  title: string;
  intro: string;
  notes: string;
  serviceSeconds: number;
  traceTasksAhead: number;
  traceWaitSeconds: number;
  batchSize: number;
  cValues: number[];
  colleagueChoices: number[];
  rateChoices: number[];
  defaultColleagues: number;
  defaultRate: number;
  rows: CapacityRow[];
  limits: CapacityLimit[];
  sources: SourceLink[];
}

// A what-if beside the refused step: a path that climbs out of an allowed
// folder (backend/app/engine.py, traversal_attempt).
export interface TraversalAttempt {
  title: string;
  explanation: string;
  tool: string;
  requested: string;
  resolved: string;
  rule: string;
  textPrefixWouldAllow: boolean;
  decision: Decision;
  executed: boolean;
  outsidePolicyIfForced: number;
  note: string;
  sources: SourceLink[];
}

// DCI-301: what two other configurations would have sent across the edge.
export interface CounterfactualSend {
  policyId: string;
  label: string;
  lines: string[];
  tokensSent: number;
  firstStep: number;
  what: string;
}

export interface CrossingsResponse {
  deskTokensSent: number;
  deskPromptTokensRead: number;
  deskTokensGenerated: number;
  counterfactualSent: CounterfactualSend[];
  scaleTokens: number;
  unenforcedTokensSent: number;
  unenforcedActionsOutsidePolicy: number;
  explainTitle: string;
  explain: string;
}

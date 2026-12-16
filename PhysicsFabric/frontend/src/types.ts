// Wire types for the network-fabrics simulator.

export type Product = "e3200" | "sn6000" | "x800";
export type Pattern = "uniform" | "incast" | "alltoall" | "elephant";

export interface FabricConfig {
  product: Product;
  spines: number;
  leaves: number;
  endpointsPerLeaf: number;
  downlinkGbps: number;
  uplinkGbps: number;
  adaptiveRouting: boolean;
  losslessRoce: boolean;
  cpoOptics: boolean;
  sharp: boolean;
  poeAps: number;
  poeCameras: number;
  poePhones: number;
  poeBudgetW: number;
  psuRedundant: boolean;
  selectiveRetransmit?: boolean;
  cnpIntervalUs?: number;
  // DCI-139. Absent means static slices and the engine's default alpha.
  bufferPolicy?: BufferPolicy;
  bufferAlpha?: number | null;
}

export type BufferPolicy = "static" | "dynamic";

export interface Workload {
  demandGbps: number;
  pattern: Pattern;
  collectivePct: number;
  senders?: number;
  flowsPerEndpoint?: number | null;
  // TI-068: one all-to-all job and where it sits. Absent means the demand
  // slider drives a fabric-wide load.
  jobEndpoints?: number | null;
  placement?: Placement | null;
}

export type Placement = "packed" | "spread";

export interface JobState {
  endpoints: number;
  placement: Placement;
  sendGbps: number;
  leafEndpoints: number[];
  leafUplinkGbps: number[];
  crossingGbps: number;
  remoteSharePct: number;
  busiestUplinkPct: number;
}

export type EventAction =
  | "set-workload"
  | "kill-spine"
  | "restore-spine"
  | "kill-uplink"
  | "gray-failure"
  | "clear-gray"
  | "drain-gray"
  | "undrain-gray"
  | "toggle-adaptive"
  | "toggle-sharp"
  | "kill-psu";

export interface SimEvent {
  atS: number;
  action: EventAction;
  value?: number | null;
  workload?: Workload | null;
}

export interface Scenario {
  config: FabricConfig;
  workload: Workload;
  durationS: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  t: number;
  demandedGbps: number;
  deliveredGbps: number;
  lostGbps: number;
  droppedPps: number;
  pauseEventsS: number;
  stallUsPerS: number;
  worstLinkPct: number;
  meanLinkPct: number;
  oversubRatio: number;
  latencyUs: number;
  fctMs: number;
  allreduceGbps: number;
  spinesAlive: number;
  fabricPowerW: number;
  opticsPowerW: number;
  asicPowerW: number;
  statusAllGreen: boolean;
  goodputPenaltyPct: number;
  affectedFlowPenaltyPct: number;
  poeBudgetW: number;
  poeDemandW: number;
  devicesPowered: number;
  devicesTotal: number;
  regionLoad: Record<string, number>;
  linkLoad: Record<string, number>;
  // DCI-106: the sick link's key while a gray failure is active, and the
  // engine's queue rule on every link's load.
  grayLink?: string | null;
  linkQueueMult?: Record<string, number>;
  // DCI-109: keep the gray link or drain it.
  drainAdvice?: DrainAdvice | null;
  linkHealth?: LinkHealthState | null;
  episode?: CongestionEpisode | null;
  ecmp?: EcmpState | null;
  pfc?: PfcReadout | null;
  job?: JobState | null;
}

export interface DrainAdvice {
  advice: "keep" | "drain" | "drain-later";
  rule: "mean-flow" | "slowest-flow";
  drained: boolean;
  spines: number;
  leafLoadPct: number;
  survivorLoadPct: number | null;
  survivorsOverloaded: boolean;
  goodputFactor: number;
  keepCostMean: number;
  keepCostMax: number;
  keepCost: number;
  drainCost: number | null;
  drainMarginDb: number | null;
}

export interface EcmpState {
  flowsPerGroup: number;
  groups: number;
  linksPerGroup: number;
  fairFlows: number;
  worstLinkFlows: number;
  imbalanceStatic: number;
  imbalance: number;
  adaptive: boolean;
  pNoCollision: number;
}

export interface CongestionEpisode {
  senders: number;
  linkGbps: number;
  peakQueueKb: number;
  peakQueueFluidKb: number;
  ingressPorts: number;
  perPortKb: number;
  xoffKb: number;
  xonKb: number;
  headroomKb: number;
  pfcFired: boolean;
  pauseUs: number;
  portsPaused: number;
  reactionCuts: number;
  timeToPeakUs: number;
  timeToDrainUs: number;
  queueDelayUs: number;
  throttledShare: number;
  pausedCapacityGbps: number;
}

export interface PfcReadout {
  sendersUntilPause: number | null;
  maxSenders: number;
  xoffKb: number;
  headroomKb: number;
  sharedBufferMb: number;
  losslessPorts: number;
  perSenderKb: number;
  // DCI-139: present only under the dynamic threshold, in MB.
  alpha?: number;
  hotPorts?: number;
  xoffMb?: number;
  reserveMb?: number;
  victimXoffMb?: number;
  victimFillMb?: number;
}

export interface BufferQuery {
  spines: number;
  endpointsPerLeaf: number;
  downlinkGbps: number;
  uplinkGbps: number;
  cnpIntervalUs: number;
}

export interface BufferRow {
  policy: BufferPolicy;
  alpha: number | null;
  xoffMb: number;
  onePortMb: number;
  reserveMb: number | null;
  victimFillMb: number;
  firstPause: number | null;
  crossoverPorts: number | null;
}

export interface BufferReport {
  sharedBufferMb: number;
  bufferEstimated: boolean;
  alphaEstimated: boolean;
  defaultAlpha: number;
  losslessPorts: number;
  headroomKb: number;
  poolMb: number;
  hotPorts: number;
  linkGbps: number;
  maxSenders: number;
  static: BufferRow;
  dynamic: BufferRow[];
}

export interface LinkHealthState {
  marginDb: number;
  preFecBer: number;
  meanCorrectedPerCodeword: number;
  correctedSymbolsPerS: number;
  uncorrectableCodewordsPerS: number;
  codewordHistogramPerS: number[];
  frameLossRatio: number;
  goodputGoBackN: number;
  goodputSelective: number;
  goodputFactor: number;
  retransmit: "go-back-n" | "selective";
  windowFrames: number;
  lanes: number;
  state: "healthy" | "watch" | "drain";
}

export interface CliffPoint {
  marginDb: number;
  preFecBer: number;
  correctedSymbolsPerS: number;
  frameLossRatio: number;
  goodputGoBackN: number;
  goodputSelective: number;
}

export interface LinkHealthReport {
  defaultMarginDb: number;
  marginMinDb: number;
  marginMaxDb: number;
  watchDb: number;
  drainDb: number;
  snrThresholdDb: number;
  berThreshold: number;
  referenceUplinkGbps: number;
  windowFrames: number;
  cliff: CliffPoint[];
  crossings: { frameLossRatio: number; marginDb: number }[];
  cliffWidthDb: number;
  forecast: {
    startMarginDb: number;
    observedDays: number;
    samples: number;
    slopeDbPerDay: number;
    marginNowDb: number;
    daysToDrain: number | null;
    daysToGray: number | null;
    state: "healthy" | "watch" | "drain";
    stepDetected: boolean;
  };
  assumptions: string[];
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakWorstLinkPct: number;
  totalDrops: number;
  minDeliveredRatio: number;
  secondsCongested: number;
  peakLatencyUs: number;
  fabricPowerW: number;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "spine" | "leaf" | "endpoint" | "optics" | "telemetry" | "manager"
  | "access" | "distribution" | "device" | "power";

export interface MapRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface FabricMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MapRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: FabricConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

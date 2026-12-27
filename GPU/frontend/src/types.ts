// Mirrors the backend pydantic models (camelCase JSON). See backend/app/models.py.

export type Phase =
  | "idle"
  | "load"
  | "compute"
  | "writeback"
  | "exchange" // spec_27: the all-gather over the die-to-die link
  | "upload" // TI-001: A and B crossing the host link
  | "download" // TI-001: C crossing back
  | "done";
export type CoreState = "idle" | "loading" | "computing" | "wrote" | "mma"; // spec_23
export type DType = "fp32" | "fp16" | "bf16" | "int8" | "fp8" | "fp4"; // spec_04 + 23
export type Regime = "memory" | "compute";
export type Execution = "cuda" | "tensor"; // spec_23

// spec_23: illustrative MMA capability; absent => no tensor path. The
// multipliers key set is the die's supported-dtype declaration.
export interface TensorSpec {
  unitsPerSM: number; // drawn, not simulated per-unit (alias gotcha: SM caps)
  mmaM: number;
  mmaN: number;
  mmaK: number;
  multipliers: Partial<Record<DType, number>>;
}

export interface SMGrid {
  rows: number;
  cols: number;
}

export interface GpuProfile {
  name: string;
  sm: SMGrid;
  coresPerSM: SMGrid;
  memory: { stacks: number; label: string };
  hasL2Bus: boolean;
  bandwidth?: { bytesPerCycle: number; macsPerCycle: number };
  // Per-SM residency limits (spec_24; Ada defaults backend-side). Same casing
  // as DeviceInfo below — plain to_camel, no PerSM alias.
  maxThreadsPerSm?: number;
  maxBlocksPerSm?: number;
  warpSize?: number;
  // spec_23: null/absent = scalar-only die (tensor requests 422).
  tensor?: TensorSpec | null;
  // spec_30: the anatomy tab's DieAnatomy id this profile draws, or null —
  // the generics are abstractions and the 4060's AD107 has no entry yet.
  dieId?: string | null;
  // spec_25: illustrative power constants (fleet ratios honest, watts not).
  power?: { idleW: number; laneW: number; byteW: number };
  // spec_27: die-to-die link. null/absent = no scale-up path (gpus=2 422s);
  // rates illustrative, ratios honest (NVLink5 = 2x NVLink4).
  link?: { label: string; bytesPerCycle: number } | null;
  // DCI-044: most shared memory one SM can give a kernel, in bytes; sourced
  // (profiles.SMEM_SOURCES) or null for the generic teaching dies.
  smemBytesPerSm?: number | null;
  thermal?: Thermal | null; // DCI-001
}

// DCI-001: the die's thermal network (all estimates).
export interface Thermal {
  cooling: "air" | "liquid";
  rDs: number;
  rSa: number;
  cDie: number;
  cSink: number;
  tAmbient: number;
  tThrottle: number;
  hysteresis: number;
  clockFloor: number;
  leakFraction: number;
  tRef: number;
  leakDoublingK: number;
}

export interface ThermalSample {
  t: number;
  tDie: number;
  tSink: number;
  powerW: number;
  leakW: number;
  clock: number;
  throughput: number;
}

export interface ThermalInfo {
  cooling: "air" | "liquid";
  seconds: number;
  sampleSeconds: number;
  substepSeconds: number;
  tAmbient: number;
  tThrottle: number;
  hysteresis: number;
  clockFloor: number;
  rTotal: number;
  tauDieS: number;
  tauSinkS: number;
  dutyCompute: number;
  dutyMemory: number;
  steadyTDie: number | null;
  peakTDie: number;
  throttledFraction: number;
  leakEnergyJoules: number;
  energyInJoules: number;
  energyOutJoules: number;
  storedJoules: number;
  balanceError: number;
  sustainedVsBurst: number;
  samples: ThermalSample[];
  wear?: WearInfo | null; // DCI-133
}

// DCI-133: the silicon wear ledger (every constant an estimate until cited).
export interface WearMechanism {
  key: string;
  name: string;
  eaEv: number;
  voltExp: number;
  freqExp: number;
  timeExp: number;
  weight: number;
  source: string;
  estimated: boolean;
}

export interface WearLife {
  clock: number;
  inletC: number;
  tDie: number | null;
  lifeYears: number | null;
}

export interface WearInfo {
  designLifeYears: number;
  referenceTDie: number;
  referenceInletC: number;
  lifeYearsAtRunRate: number;
  damageByMechanism: Record<string, number>;
  sampleRates: number[];
  lifeIfClock: WearLife[];
  lifeIfCoolant: WearLife[];
  mechanisms: WearMechanism[];
}

export type WorkloadKind = "matmul" | "mlp_step" | "llm_decode";

export interface Workload {
  kind: WorkloadKind;
  N: number;
  // Rectangular matmul (spec_22): A is M×K, B is K×N, C is M×N.
  // 0 (or omitted) means "= N" — the square default. mlp_step is square-only.
  M?: number;
  K?: number;
  dtype: DType;
  seed?: number;
  tileSize?: number;
  doubleBuffer?: boolean;
  steps?: number; // SGD steps for mlp_step (spec_06)
  // spec_24: threads per block; 0 (or omitted) = derived (one tile = one
  // block). Feeds the occupancy read-out only — never the trace.
  blockSize?: number;
  // LLM decode (spec_26): starting KV-cache length (8–64) and the prefill
  // contrast switch. Ignored by other kinds.
  kvLen?: number;
  prefill?: boolean;
  // spec_23: "cuda" (default) is the scalar path, byte-for-byte unchanged;
  // "tensor" steps whole mmaK-rank MMA chunks per state.
  execution?: Execution;
  // spec_27: 1 (default) or 2 — split C's rows across two dies of this
  // profile, then pay an explicit exchange over the link. matmul only.
  gpus?: number;
  // DCI-016: ask for summary.tilePoints (the roofline chart's tile sweep).
  // Off by default server-side, so older requests get the older summary.
  roofline?: boolean;
  // DCI-019: how the A tile sits in shared memory ("row" default) and the
  // opt-in for summary.smem (the bank read-out) when the layout is "row".
  smemLayout?: SmemLayout;
  banks?: boolean;
  waves?: boolean; // DCI-024: ask for summary.waves
  // DCI-029: illustrative L2 (blocks; 0 = none) and the tile visit order.
  l2Blocks?: number;
  tileOrder?: TileOrder;
  groupRows?: number;
  // DCI-040: pipeline parallelism (mlp_step on two dies).
  pipeline?: "gpipe" | "1f1b" | null;
  microbatches?: number;
  // DCI-044: llm_decode's attention kernel, and the books even when unfused.
  attention?: AttentionMode;
  attentionBooks?: boolean;
  // DCI-045: speculative decoding (llm_decode, decode, unfused only).
  speculativeK?: number; // 0 = off
  draftNoise?: number; // perturbation scale, in units of each weight's rms
  // DCI-001: the long run's temperature (matmul, one die).
  thermal?: boolean;
  thermalSeconds?: number;
  ambientC?: number | null;
  // DCI-118: price the trace's power edges on the die's ladder.
  pdn?: boolean;
  pdnRampNs?: number;
  pdnStretch?: "off" | "naive" | "hysteresis";
  // TI-001: "host" adds the upload and download steps (matmul, one die).
  operands?: "resident" | "host";
  reuseCount?: number; // multiplies sharing one copy of B (1 to 1000)
  // DCI-133: the silicon wear-out ledger over the thermal run.
  wear?: boolean;
  designLifeYears?: number;
}

/** TI-001: one row of GET /api/host-links. */
export interface HostLinkEntry {
  profile: string;
  label: string;
  ratioToMemory: number;
  linkGbS: number;
  memoryGbS: number;
  fp32Tmacs: number | null;
  source: string;
}

/** TI-001: Summary.host, present only when the operands start on the host. */
export interface HostTransfer {
  label: string;
  source: string;
  bytesPerCycle: number;
  upBytes: number;
  downBytes: number;
  uploadCycles: number;
  downloadCycles: number;
  linkCycles: number;
  serialTotalCycles: number;
  pipelinedTotalCycles: number;
  reuseCount: number;
  bytesPerMultiply: number;
  linkCyclesPerMultiply: number;
  intensity: number;
  ridgePoint: number;
  regime: "link" | "device";
  crossoverN: number;
  crossoverNReal: number | null;
}

export interface SimState {
  cycle: number;
  phase: Phase;
  k: number;
  macDone: number;
  macTotal: number;
  memActive: boolean;
  coreState: CoreState[];
  activeCores: number;
  utilization: number;
  // Tiling context (spec_03); null outside a tile. Indices are in tile units.
  tileRow: number | null;
  tileCol: number | null;
  kTile: number | null;
  // Bandwidth model (spec_04)
  stalled: boolean;
  cycleCost: number;
  // Double-buffering (spec_05): next tile loading in the background during compute
  prefetching: boolean;
  // MLP op context (spec_06); null for plain matmul workloads. opIndex is
  // global across steps (stepIndex * opsPerStep + position).
  opIndex: number | null;
  opCount: number | null;
  opName: string | null;
  stepIndex: number | null;
  // spec_23: this compute step is one MMA instruction (the owning SM lights
  // as a block) consuming ranksPerStep k-ranks at once.
  mma: boolean;
  ranksPerStep: number | null;
  // spec_25: illustrative watts this state burns; joules at the cursor are
  // the replay-to-cursor sum of powerWatts × cycleCost.
  powerWatts: number;
  // spec_27: which die this state's coreState[] describes. null for
  // single-GPU traces and the shared idle/exchange/done states.
  gpu: number | null;
}

// --- MLP training step (spec_06) ---

export interface MlpOp {
  name: string;
  kind: "matmul" | "pointwise" | "fused"; // DCI-044: "fused" attention op
  a: number[][] | null;
  b: number[][] | null;
  aLabel: string | null;
  bLabel: string | null;
  cLabel: string | null;
}

export interface MlpInfo {
  ops: MlpOp[]; // steps × opsPerStep, aligned with SimState.opIndex
  opsPerStep: number;
  loss: number[]; // one per step
  eta: number;
}

// --- LLM decode (spec_26): ops reuse the MlpOp wire shape ---

export interface LlmInfo {
  ops: MlpOp[]; // variable per token: 6+2B matmuls + 5 pointwise
  opsPerToken: number[]; // op-strip boundaries; sums to ops.length
  kvLen: number[]; // cache length S_t per token — grows by one row
  intensity: number[]; // MACs/byte per token — the number to watch
  softmaxRow: number[]; // final token's stream-0 attention weights
  prefill: boolean;
  fusedBlocks?: FusedBlock[] | null; // DCI-044: only for fused attention
  specPasses?: SpecPass[] | null; // DCI-045: only when speculativeK > 0
}

// DCI-045: one speculative pass (token ids in the toy's N-token vocabulary).
export interface SpecPass {
  proposed: number[];
  ratio: number[]; // min(1, p/q) per tested proposal
  accepted: number;
  emitted: number[]; // accepted prefix + one target token
  kvLen: number;
}

export interface SpecK {
  k: number;
  verifyCost: number;
  expectedTokens: number;
  speedup: number;
}

export interface SpecInfo {
  k: number;
  draftNoise: number;
  draftCost: number;
  passes: number;
  proposed: number;
  evaluated: number;
  accepted: number;
  measuredAlpha: number;
  tokens: number;
  tokensPerPass: number;
  expectedTokensPerPass: number;
  cyclesPerToken: number;
  plainCyclesPerToken: number;
  speedupVsPlainDecode: number;
  bestK: number;
  byK: SpecK[];
}

// DCI-044: one (query block, key block) step of the fused attention op —
// the online softmax's running max m, running sum l and unnormalised O.
export interface FusedBlock {
  opIndex: number;
  stateIndex: number; // trace position of this block's compute state
  row0: number;
  row1: number;
  col0: number;
  col1: number;
  m: number[];
  l: number[];
  o: number[][];
}

// DCI-044: the attention kernels' memory books at one real size.
export interface AttentionScale {
  seqLen: number;
  headDim: number;
  dtypeBytes: number;
  smemBytes: number;
  blockRows: number;
  blockCols: number;
  queryBlocks: number;
  unfusedBytes: number;
  fusedBytes: number;
  ratio: number;
  footprintUnfused: number;
  footprintFused: number;
  thisDie: boolean;
}

export type AttentionMode = "unfused" | "fused";

export interface AttentionInfo {
  mode: AttentionMode;
  blockRows: number;
  blockCols: number;
  queryBlocks: number;
  keyBlocks: number;
  unfusedBytes: number;
  fusedBytes: number;
  footprintUnfused: number;
  footprintFused: number;
  smemBytesPerSm: number;
  smemSourced: boolean;
  scale: AttentionScale[];
}

// spec_24: the launch's resident-warp budget. Fixed at launch, so it rides on
// Summary, never per-state.
export interface Occupancy {
  blockSize: number;
  warpsPerBlock: number;
  blocksResident: number;
  occupancyPct: number;
  limiter: "threads" | "blocks" | "none";
}

// DCI-016: one tile size placed on the roofline (backend RooflinePoint).
export interface RooflinePoint {
  tileSize: number;
  arithmeticIntensity: number; // MACs per byte at that T
  attainableMacsPerCycle: number; // the roof's height there
}

export interface Summary {
  bytesMoved: number;
  loadCyclesTotal: number;
  computeCyclesTotal: number;
  arithmeticIntensity: number;
  ridgePoint: number;
  regime: Regime;
  serialCycles: number;
  pipelinedCycles: number;
  occupancy: Occupancy; // spec_24
  // spec_25 energy ledger (illustrative joules; comparisons are the product).
  energyJoules: number;
  avgPowerWatts: number;
  joulesPerMac: number;
  // spec_27: the all-gather's modeled cost and serial ÷ (max(die) + exchange)
  // — always < 2. Neutral 0 / 1.0 when gpus=1.
  exchangeCycles: number;
  scaleupSpeedup: number;
  // DCI-016: present only when the request set workload.roofline, and never
  // for llm_decode's decode accounting. Absent means: draw no hollow dots.
  tilePoints?: RooflinePoint[] | null;
  smem?: SmemInfo | null; // DCI-019
  waves?: WaveInfo | null; // DCI-024
  l2?: L2Info | null; // DCI-029
  pipeline?: PipelineInfo | null; // DCI-040
  attention?: AttentionInfo | null; // DCI-044
  speculative?: SpecInfo | null; // DCI-045
  thermal?: ThermalInfo | null; // DCI-001
  pdn?: PdnInfo | null; // DCI-118
  host?: HostTransfer | null; // TI-001
}

// DCI-118: the power-delivery ladder (every constant illustrative).
export interface PdnStageInfo {
  name: string;
  lH: number;
  rOhm: number;
  cF: number;
  esrOhm: number;
  zOhm: number;
  fHz: number;
  zeta: number;
}

export interface PdnEdge {
  state: number;
  deltaW: number;
  edgeAmps: number;
  droopMv: number;
  droopBeyondLoadlineMv: number;
  guardbandNeededMv: number;
}

export interface PdnRampRow {
  rampNs: number;
  peakSagMv: number;
  beyondLoadlineMv: number;
  boundMv: number;
  guardbandMv: number;
  guardbandPowerCost: number;
  rampWorkCost: number;
}

export interface StretchInfo {
  mode: "naive" | "hysteresis";
  releaseNs: number;
  worstBeyondLoadlineMv: number;
  trips: number;
  settledNs: number | null;
  spanNs: number;
  lostNs: number;
  stretchedFraction: number;
  meanClockLastUs: number;
}

export interface PdnInfo {
  vddV: number;
  tolerance: number;
  rTotalOhm: number;
  rampNs: number;
  edgesPerSecond: number;
  stages: PdnStageInfo[];
  edges: PdnEdge[];
  worstState: number | null;
  worstEdgeAmps: number;
  worstDroopMv: number;
  worstBeyondLoadlineMv: number;
  budgetMv: number;
  minSafeRampNs: number | null;
  guardbandNeededMv: number;
  guardbandPowerCost: number;
  rampWorkCost: number;
  stretch?: StretchInfo | null;
}

export interface PdnLadder {
  profile: string;
  vddV: number;
  tolerance: number;
  stages: PdnStageInfo[];
  source: string;
}

export interface PdnView {
  profile: string;
  vddV: number;
  tolerance: number;
  vMin: number;
  rTotalOhm: number;
  targetImpedanceOhm: number;
  fullDieWatts: number;
  edgeAmps: number;
  loadlineMv: number;
  budgetMv: number;
  stages: PdnStageInfo[];
  stageBoundsNs: number[];
  minSafeRampNs: number | null;
  rampNs: number;
  wave: { tNs: number; v: number }[];
  stepWave: { tNs: number; v: number }[];
  table: PdnRampRow[];
  edgesPerSecond: number;
  stretch: StretchInfo[];
  source: string;
}

export interface SimulateResponse {
  profile: GpuProfile;
  workload: Workload;
  totalCores: number;
  macTotal: number;
  // Resolved dims (spec_22): the 0-sentinel applied server-side.
  m: number;
  k: number;
  n: number;
  tileSize: number;
  summary: Summary;
  a: number[][];
  b: number[][];
  trace: SimState[];
  mlp?: MlpInfo | null; // spec_06
  llm?: LlmInfo | null; // spec_26
}

// --- Die anatomy (annotated real-GPU floorplans; backend/app/anatomy.py) ---

export type RegionKind =
  | "compute"
  | "l2"
  | "mem"
  | "nvlink"
  | "io"
  | "media"
  | "cache"
  | "fabric";

// Real photograph of a part, served as a local file from public/photos/ (never
// hotlinked). `credit` is the attribution recorded in GPU/photos.lock.json —
// always render it next to the image.
export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DieRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo?: Photo | null;
}

export interface DieAnatomy {
  id: string;
  name: string;
  vendor: string;
  architecture: string;
  process: string;
  dieSize: string;
  transistors: string;
  year: number;
  width: number;
  height: number;
  regions: DieRegion[];
  stats: { label: string; value: string }[];
  sources: { label: string; url: string }[];
  overview: string;
  photo?: Photo | null;
}

export function totalCores(p: GpuProfile): number {
  return p.sm.rows * p.sm.cols * p.coresPerSM.rows * p.coresPerSM.cols;
}

// -- Live CUDA co-browsing (spec_08 + specs 10/12/14/15/16/17/18).
// Mirrors backend/app/live.py and tour.py. -----------------------------------

export type Dim3 = [number, number, number];

export interface DeviceInfo {
  name: string;
  smCount: number;
  maxThreadsPerSm: number | null;
  warpSize: number | null;
  vramMb: number | null;
}

export interface SmActivity {
  smId: number;
  blocksRun: number; // blocks this SM ran in the current kernel
  busy: boolean;
  estimated: boolean; // spec_16: scaled from a declared sample
}

export interface BlockSpan {
  smId: number;
  startNorm: number; // 0..1 over the kernel's own span (spec_10)
  endNorm: number;
}

export interface LiveState {
  sessionId: string;
  tMs: number;
  kind: "kernel" | "sample" | "device" | "progress";
  device: DeviceInfo | null;
  kernel: string | null;
  grid: Dim3 | null;
  block: Dim3 | null;
  smActivity: SmActivity[];
  recordsDropped: number; // >0: the probe truncated records; frame is partial
  running: boolean; // spec_14: kernel mid-flight (progress frames)
  blockSpans: BlockSpan[] | null; // spec_10
  spansSampled: boolean;
  source: "probe" | "cupti"; // spec_17: cupti = timing-only
  occupancySource: "theoretical" | "measured";
  // spec_28: "modeled" = SM placement invented by a fleet remap; recordedOn
  // then names the die the data was actually measured on.
  placement: "measured" | "modeled";
  recordedOn: string | null;
  occupancyPct: number | null;
  elapsedMs: number | null;
  utilPct: number | null;
  vramMb: number | null;
  powerW: number | null;
  tempC: number | null;
}

export interface LiveSessionInfo {
  id: string;
  name: string;
  eventCount: number;
  active: boolean;
}

// spec_15 (+ spec_20 #7 history): latest calibration per metric.
export type Measurements = Record<
  string,
  {
    value: number;
    kernel: string | null;
    measuredAt: string;
    history?: number[];
    // The session's device_info name when the measurement arrived inside a
    // session that had one; absent on older records.
    device?: string | null;
  }
>;

// spec_20 #1.
export interface SessionSummary {
  sessionId: string;
  frames: number;
  kernelLaunches: number;
  deviceName: string | null;
  durationMs: number;
  kernelStats: {
    kernel: string;
    runs: number;
    bestMs: number | null;
    worstMs: number | null;
  }[];
}

// spec_18: lesson tours.
export interface TourStep {
  id: string;
  title: string;
  script: string;
  lessonId: string;
  cursor: number;
  provenance: "hardware" | "representative";
  experiment: string | null;
  // spec_30: optional hash URL rendered as a real button ("#", "#anatomy/…",
  // "#anatomy/<a>/vs/<b>", "#live"). Authored backend-side as data.
  link: string | null;
}

export interface LessonTour {
  id: string;
  title: string;
  intro: string;
  steps: TourStep[];
}

// --- spec_30: the cross-navigation atlas (GET /api/atlas) --------------------

export interface AtlasPair {
  profileName: string;
  dieId: string;
  deviceMatch: string[]; // substrings matched against live device names
}

export interface Atlas {
  pairs: AtlasPair[];
}

// The Live tab's die badge: a reported device name → the die it draws, or
// null (the local 4060 stays unbadged until an AD107 anatomy lands).
export function dieForDevice(
  atlas: Atlas | null,
  deviceName: string | null | undefined,
): string | null {
  if (!atlas || !deviceName) return null;
  for (const p of atlas.pairs) {
    if (p.deviceMatch.some((m) => deviceName.includes(m))) return p.dieId;
  }
  return null;
}

// DCI-005: POST /api/tune — the tile / double-buffer / execution search.
export interface TuneConfig {
  tileSize: number; // slider value searched (0 = whole matrix)
  effectiveTile: number;
  doubleBuffer: boolean;
  execution: Execution;
  cycles: number; // serialCycles or pipelinedCycles, as the Counters show
  energyJoules: number; // the spec_25 ledger the run would report
  joulesPerMac: number;
  ledgerCycles: number;
  bytesMoved: number;
  loadCycles: number;
  computeCycles: number;
  hiddenLoadFraction: number;
  regime: Regime;
}

export interface TuneSkip {
  execution: Execution;
  reason: string;
}

export interface TuneResult {
  dtype: DType;
  configs: TuneConfig[];
  bestCycles: number; // index into configs
  bestEnergy: number;
  bestJoulesPerMac: number;
  pareto: number[];
  reasonCycles: string;
  reasonEnergy: string;
  skipped: TuneSkip[];
}

// DCI-019: shared-memory banks.
export type SmemLayout = "row" | "transposed" | "transposed_padded";

export interface SmemInfo {
  layout: SmemLayout;
  banks: number;
  conflictDegree: number; // worst warp's cycles for one full A-tile store
  replayCycles: number; // extra cycles over the whole run
  storeStrideElements: number;
  bytesPerTile: number;
  bankLoads: number[]; // distinct words per bank, worst warp, full tile
}

// DCI-024: wave quantization (summary.waves, opt-in with workload.waves).
export interface WaveInfo {
  sms: number;
  tiles: number;
  waves: number;
  idleSms: number;
  waveEfficiency: number;
  idealCycles: number;
  makespanDpCycles: number;
  makespanSkCycles: number;
  splitTiles: number;
  fixupCycles: number;
  schedule: "data_parallel" | "stream_k";
  serialCyclesWaves: number;
  pipelinedCyclesWaves: number;
  smWorkMacs: number[];
  smWorkMacsSk: number[];
}

// DCI-029: the L2 read-out.
export type TileOrder = "row" | "col" | "grouped";

export interface L2Info {
  capacityBlocks: number;
  tileOrder: TileOrder;
  groupRows: number;
  blockLoads: number;
  hits: number;
  misses: number;
  compulsoryMisses: number;
  hitRate: number;
  dramBytes: number;
  compulsoryBytes: number;
  noCacheBytes: number;
  loadHits: number[]; // per load in visit order: bit 0 = A hit, bit 1 = B hit
}

// DCI-040: the pipeline read-out.
export interface PipelineOp {
  op: "F0" | "B0" | "S1" | "U" | "fwd" | "bwd";
  microbatch: number | null;
  die: number | null;
  start: number;
  end: number;
  firstState: number;
  lastState: number;
  step: number;
}

export interface PipelineInfo {
  schedule: "gpipe" | "1f1b";
  microbatches: number;
  rowsPerMicrobatch: number;
  stageCycles: number[];
  opCycles: number[];
  transferCycles: number;
  makespanCycles: number;
  oneDieCycles: number;
  speedup: number;
  bubbleFraction: number;
  stashBytes: number;
  timeline: PipelineOp[];
}

// --- DCI-208: a mixture-of-experts layer on the two dies (POST /api/moe) ---

export interface MoeParams {
  topK: number;
  skew: number;
  capacityFactor: number;
  mode: "padded" | "dropless";
  placement: "index" | "round_robin" | "lpt";
  routerSeed?: number;
}

export interface MoeOp {
  op: "gate" | "dispatch" | "expert" | "combine";
  die: number | null;
  expert: number | null;
  rows: number;
  start: number;
  end: number;
  firstState: number;
  lastState: number;
}

export interface MoeExpert {
  expert: number;
  die: number;
  routed: number;
  processed: number;
  dropped: number;
  rowsRun: number;
  cycles: number;
}

export interface MoeScaleRow {
  skew: number;
  hottestOverFair: number;
  dropCf100: number;
  dropCf125: number;
  dropCf150: number;
  dropCf200: number;
  cfForOnePercent: number;
  busiestIndex: number;
  busiestRoundRobin: number;
  busiestLpt: number;
  busiestLptEqual: number;
  maxExpertsOnAGpuLpt: number;
  paddedOverLpt: number;
  onePerGpuHottest: number;
  replicasHottest: number;
  expertCopies: number;
}

export interface MoeInfo {
  experts: number;
  tokens: number;
  hidden: number;
  capacity: number | null;
  routed: number;
  processed: number;
  dropped: number;
  picks: number[][];
  expertRows: MoeExpert[];
  dieCycles: number[];
  gateCycles: number[];
  transferCycles: number[];
  transferBytes: number[];
  stepCycles: number;
  oneDieCycles: number;
  speedup: number;
  paddedRows: number;
  timeline: MoeOp[];
  scale: MoeScaleRow[];
  scaleAllToAllBytes: number;
  notes: string[];
}

export interface MoeResponse {
  macTotal: number;
  trace: SimState[];
  info: MoeInfo;
}

// DCI-388: accumulator precision and summation order (POST /api/numerics,
// GET /api/numerics/study). Mirrors backend/app/models.py.
export type AccDType = "fp32" | "fp16" | "bf16";

export interface NumericsParams {
  accDtype: AccDType;
  chunkSum: boolean;
  splitK: number;
}

export interface NumericsCell {
  i: number;
  j: number;
  exact: number;
  rounded: number;
  relErr: number;
}

export interface NumericsResponse {
  inputDtype: AccDType;
  accDtype: AccDType;
  chunkSum: boolean;
  order: "running" | "chunked";
  m: number;
  k: number;
  n: number;
  tileSize: number;
  states: number;
  maxStepRanks: number;
  cExact: number[][];
  cRounded: number[][];
  chunkEnds: number[];
  partials: number[][][];
  maxRelErr: number[];
  wrongCells: number[];
  stalledAdds: number[];
  cells: number;
  wrongCellsFinal: number;
  stalledAddsTotal: number;
  worstRelErr: number;
  worstCell: NumericsCell | null;
  productsRounded: number;
  termsAreIntegers: boolean;
  largestExact: number;
  integersExactTo: number;
  bound: {
    order: "running" | "chunked";
    additions: number;
    unitRoundoff: number;
    value: number | null;
  };
  stall: { term: number; what: "smallest" | "mean" | "largest"; fromValue: number }[];
  split: { workers: number; wrongCells: number; maxRelErr: number } | null;
  digest: string;
}

export interface NumericsStudyRow {
  k: number;
  fp32Running: number;
  fp16Running: number;
  bf16Running: number;
  fp16Blocked16: number;
  fp16BlockedSqrt: number;
  fp16Chunk16Fp32: number;
  fp16Split16: number;
}

export interface NumericsStudy {
  seed: number;
  trials: number;
  positive: NumericsStudyRow[];
  centred: NumericsStudyRow[];
  bounds: {
    k: number;
    fp16Running: number | null;
    fp16BlockedSqrt: number | null;
    fp16Chunk16Fp32: number | null;
    bf16Running: number | null;
    fp32Running: number | null;
  }[];
  stagnation: {
    acc: AccDType;
    fromValue: number;
    toValue: number;
    spacing: number;
    lost: number;
    mean: number;
    shortfall: number;
  }[];
  drift: { acc: AccDType; k: number; exactMean: number; modelEnd: number; measuredLow: number }[];
}

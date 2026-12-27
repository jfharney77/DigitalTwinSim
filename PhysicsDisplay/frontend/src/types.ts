// Wire types for the display physics simulator. These mirror the pydantic
// models in backend/app/models.py (snake_case → camelCase).

export type PanelModel =
  | "edge-27" | "miniled-32" | "ipsblack-40" | "ipsblack-27als" | "ipsblack-27qhd"
  | "va-34c";
export type ContentProfile = "dark" | "mixed" | "bright" | "hdr";
export type AlsRange = "low" | "mid" | "high";
export type DownstreamPort = "tb4" | "usbc1" | "usbc2" | "usba-bc" | "usba";

export interface DisplayConfig {
  model: PanelModel;
  brightnessPct: number;
  content: ContentProfile;
  localDimming: boolean;
  hubLaptopW: number;
  // DCI-062 / DCI-132: absent unless the scenario uses them.
  downstreamW?: Partial<Record<DownstreamPort, number>> | null;
  ambientLux?: number | null;
  autoBrightness?: boolean | null;
  alsRange?: AlsRange | null;
  // DCI-312: eye to screen centre, cm. Absent, no viewing fields are served.
  seatCm?: number | null;
}

export interface Lifecycle {
  hoursPerDay: number;
  daysPerYear: number;
  serviceYears: number;
  gridKgco2PerKwh: number;
}

export type EventAction =
  | "set-brightness"
  | "set-content"
  | "set-dimming"
  | "hub-plug"
  | "hub-unplug"
  | "standby"
  | "wake"
  | "set-ambient"
  | "set-auto-brightness"
  | "set-seat";

export interface SimEvent {
  atS: number;
  action: EventAction;
  value?: number | null;
  content?: ContentProfile | null;
}

export interface Scenario {
  config: DisplayConfig;
  lifecycle: Lifecycle;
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
  on: boolean;
  brightnessPct: number;
  content: ContentProfile;
  electronicsW: number;
  backlightW: number;
  hubOutW: number;
  hubLossW: number;
  dcPowerW: number;
  acPowerW: number;
  heatW: number;
  litFraction: number;
  zonesLit: number;
  cumulativeWh: number;
  downstreamW?: number;
  ambientLux?: number;
  autoBrightnessPct?: number;
  // TI-032: only when HDR is held below the class's peak.
  peakNits?: number;
  limited?: boolean;
  // DCI-397: only on a class with a listed native contrast. Luminances in
  // nits; contrasts are N in "N:1". Low and High are the reflectance band.
  whiteNits?: number;
  reflectedNits?: number;
  blackNits?: number;
  contrastSeen?: number;
  contrastSeenLow?: number;
  contrastSeenHigh?: number;
  contrastOrdinaryIps?: number;
  // DCI-312: only when the scenario names a seat, on the curved VA class.
  // Angles are degrees off the normal at the left or right edge (exact);
  // contrasts are dark-room estimates; shares are 0 to 1 of the width.
  seatCm?: number;
  edgeAngleDeg?: number;
  edgeContrast?: number;
  shareAbove1500?: number;
  flatEdgeAngleDeg?: number;
  flatEdgeContrast?: number;
  flatShareAbove1500?: number;
}

// DCI-312: GET /api/viewing.
export interface ViewingRow {
  seatCm: number;
  flatAngleDeg: number;
  curvedAngleDeg: number;
  verticalAngleDeg: number;
  flatContrast: number;
  curvedContrast: number;
  otherFlatContrast: number;
  otherCurvedContrast: number;
  flatShare: number;
  curvedShare: number;
}

export interface ViewingProfile {
  seatCm: number;
  curved: number[];
  flat: number[];
}

export interface ViewingResponse {
  estimated: boolean;
  equation: string;
  note: string;
  model: PanelModel;
  product: string;
  widthMm: number;
  heightMm: number;
  radiusMm: number;
  halfAngleDeg: number;
  sagittaMm: number;
  nativeContrast: number;
  phiHalfDeg: number;
  otherContrast: number;
  otherPhiHalfDeg: number;
  threshold: number;
  columns: number;
  table: ViewingRow[];
  profiles: ViewingProfile[];
}

// DCI-397: GET /api/contrast.
export interface ContrastRow {
  lux: number;
  reflectedNits: number;
  blackNits: number;
  contrast: number;
  ordinary: number;
  advantage: number;
  contrastLowReflectance: number;
  contrastHighReflectance: number;
}

export interface ContrastResponse {
  estimated: boolean;
  equation: string;
  note: string;
  reflectance: number;
  reflectanceLow: number;
  reflectanceHigh: number;
  ordinaryContrast: number;
  classes: {
    model: PanelModel;
    whiteNits: number;
    nativeContrast: number;
    halfAdvantageLux: number;
    halfAdvantageLuxLowReflectance: number;
    halfAdvantageLuxHighReflectance: number;
    table: ContrastRow[];
    curve: ContrastRow[];
  }[];
}

// TI-032: GET /api/hdr-window.
export interface HdrWindowPoint {
  litPct: number;
  nits: number;
  backlightW: number;
  limited: boolean;
}

export interface HdrWindow {
  estimated: boolean;
  note: string;
  classes: {
    model: PanelModel;
    peakNits: number;
    ceilingW: number;
    dimmingOn: HdrWindowPoint[];
    dimmingOff?: HdrWindowPoint[];
  }[];
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface CarbonBreakdown {
  embodiedKg: number;
  useKg: number;
  lifetimeKg: number;
  embodiedPct: number;
  usePct: number;
  annualKwh: number;
  avgOnPowerW: number;
}

export interface Summary {
  peakAcW: number;
  steadyAcW: number;
  standbyW: number;
  carbon: CarbonBreakdown;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "panel"
  | "backlight"
  | "electronics"
  | "hub"
  | "power"
  | "chassis";

export interface PanelRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface PanelMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PanelRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ModelPreset {
  id: string;
  name: string;
  blurb: string;
  config: DisplayConfig;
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

export interface ConstantEntry {
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
  blurb: string;
}

export interface ConstantsResponse {
  constants: Record<string, ConstantEntry>;
}

// DCI-062: GET /api/link — the link budget per input, per class.
export interface LinkBudget {
  link: string;
  linkName: string;
  rawGbps: number;
  payloadGbps: number;
  ratio: number;
}

export interface InputReadout {
  input: string;
  link: string;
  budget8Bit: LinkBudget;
  budget10Bit: LinkBudget;
  dellSays: string;
  dscStated: boolean;
  verdict: string;
}

export interface InputsResponse {
  model: PanelModel;
  mode: string;
  width: number;
  height: number;
  hz: number;
  sourceUrl: string;
  readOn: string;
  inputs: InputReadout[];
  note: string;
}

// DCI-132: GET /api/als — the estimated auto-brightness law.
export interface AlsResponse {
  estimated: boolean;
  source: string;
  midCurve: { lux: number; pct: number }[];
  rangeShiftPct: number;
  tauS: number;
  classes: PanelModel[];
}

// GET /api/response (DCI-313): the va-34c grey-to-grey matrix, estimates.
export interface ResponseCell {
  start: number;
  end: number;
  volts: number;
  ms: number | null;
  overshootPercent: number;
  residualPercent: number;
}

export interface ResponseMode {
  key: "normal" | "fast" | "extreme";
  label: string;
  dellMs: number;
  dellWords: string;
  strength: number;
  fastestMs: number;
  medianMs: number;
  slowestMs: number;
  landed: number;
  summary: string;
  rows: string[][][];
  cells: ResponseCell[];
}

export interface ResponseMatrix {
  estimated: boolean;
  model: string;
  title: string;
  note: string;
  limits: string;
  frameHz: number;
  levels: number[];
  levelPercentOfWhite: number[];
  modes: ResponseMode[];
  caption: string;
  dellSource: string;
  sources: { label: string; url: string }[];
}

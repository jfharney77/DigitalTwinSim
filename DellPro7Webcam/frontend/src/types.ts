import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro 7 Webcam visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "environment"
  | "subject"
  | "optics"
  | "sensor"
  | "processor"
  | "audio"
  | "security"
  | "interface"
  | "host";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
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

export interface TwinAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LaptopAnatomy = TwinAnatomy;

export type ShiftPhase = "join" | "daylight" | "dusk" | "evening" | "end";
export type Mode = "2160p60" | "2160p30" | "1080p60" | "1080p30" | "720p60" | "720p30";
export const MODES: Mode[] = ["2160p60", "2160p30", "1080p60", "1080p30", "720p60", "720p30"];

export interface ShiftState {
  step: number;
  phase: ShiftPhase;
  label: string;
  description: string;
  activeRegions: string[];
  minute: number;
  mode: Mode;
  fps: number;
  outputHeightPx: number;
  sensorPixelsPerOutput: number;
  hdr: boolean;
  lamp: boolean;
  roomLux: number;
  sceneLux: number;
  sensorLux: number;
  frameTimeMs: number;
  exposureMs: number;
  exposureLimitMs: number;
  frameTimeLimited: boolean;
  gainDb: number;
  electrons: number;
  shotNoiseE: number;
  readNoiseE: number;
  snr: number;
  snr2160p60: number;
  snr2160p30: number;
  snr1080p30: number;
  snr720p30: number;
  minSnrSoFar: number;
  outputMegapixels: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only when anti-flicker is on.
  antiFlicker?: AntiFlicker;
  flickerPeriodMs?: number;
  banding?: boolean;
  snrFlickerOff?: number;
}

export type AntiFlicker = "off" | "50" | "60";

export interface ModeSwitch {
  minute: number;
  mode: Mode;
}

export interface Scenario {
  mode: Mode;
  switches: ModeSwitch[];
  lampOnMinute: number | null;
  hdrOnMinute: number | null;
  callMinutes: number;
  antiFlicker?: AntiFlicker; // left off the wire when off
}

export interface FrameRow {
  lux: number;
  mode: Mode;
  exposureMs: number;
  electrons: number;
  snr: number;
}

export interface ShiftResponse {
  trace: ShiftState[];
  viz?: Viz | null;
  scenario: string;
  inputs: Scenario;
  table: FrameRow[];
  introTitle: string;
  intro: string;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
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

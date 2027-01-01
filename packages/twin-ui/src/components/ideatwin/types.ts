// Wire types of a one-idea twin, mirroring twinkit/oneidea.py (snake_case
// there, camelCase here).
import type { LivePicture } from "../livecompare";

export type Tone = "on" | "second" | "good" | "warn" | "off";

/** What the map's colours stand for here, and the colour of each ledger row ("rest" is an empty place). */
export interface IdeaColours {
  meanings: Partial<Record<Tone, string>>;
  ledger: Record<string, Tone | "rest">;
}

export interface IdeaStat {
  label: string;
  value: string;
}

export interface IdeaRegion {
  id: string;
  kind: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  parent: string | null;
  gauge: "none" | "up" | "right";
  /** [columns, rows] of small cells, or empty. */
  grid: number[];
}

export interface IdeaFact {
  text: string;
  known: "dell" | "other" | "arithmetic" | "illustrative";
  source: { label: string; url: string } | null;
  readOn: string;
}

export interface IdeaAnatomy {
  id: string;
  name: string;
  vendor: string;
  tagline: string;
  width: number;
  height: number;
  leftCaption: string;
  rightCaption: string;
  kindLabels: Record<string, string>;
  regions: IdeaRegion[];
  stats: IdeaStat[];
  facts: IdeaFact[];
  sources: { label: string; url: string }[];
  overview: string;
  livePictures: LivePicture[];
}

export interface IdeaLook {
  regionId: string;
  tone: Tone;
  text: string;
  fill: number | null;
  cells: { tone: Tone; count: number }[];
}

/** A block drawn as one upright bar. Every number is a share of the bar, 0 to 1. */
export interface IdeaBar {
  regionId: string;
  parts: { tone: Tone; share: number; label: string }[];
  marks: { at: number; label: string }[];
  outlines: { start: number; share: number; label: string }[];
}

export interface IdeaLine {
  source: string;
  target: string;
  tone: Tone;
  weight: number;
  label: string;
  moving: boolean;
}

export interface IdeaLedger {
  title: string;
  unit: string;
  rows: { label: string; value: number; note: string }[];
  totalLabel: string;
  total: number;
  basis: "arithmetic" | "illustrative";
}

export interface IdeaState {
  step: number;
  phase: string;
  label: string;
  description: string;
  when: string;
  activeRegions: string[];
  looks: IdeaLook[];
  lines: IdeaLine[];
  readouts: IdeaStat[];
  bars?: IdeaBar[];
  ledger: IdeaLedger | null;
  cycleCost: number;
}

export interface IdeaWhatIf {
  title: string;
  intro: string;
  knobs: { id: string; label: string; options: string[]; default: number }[];
  cells: { key: string; ledger: IdeaLedger; headline: string; tone: Tone }[];
}

export interface IdeaResponse {
  intro: string;
  actPhase: string;
  actTitle: string;
  trace: IdeaState[];
  whatIf: IdeaWhatIf | null;
  colours?: IdeaColours | null;
}

export interface IdeaCategory {
  id: string;
  name: string;
  blurb: string;
  limits: string;
  regionIds: string[];
  options: { id: string; name: string; summary: string; details: string }[];
}

export interface IdeaUseCase {
  id: string;
  title: string;
  summary: string;
  narrative: string[];
  config: { categoryId: string; optionId: string; qty: number; rationale: string }[];
  outcomes: IdeaStat[];
}

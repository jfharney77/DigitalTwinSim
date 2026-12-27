// DCI-301: the record StackView keeps on the map. Pure, with no React and no
// DOM, so `npm test` runs it under Node against the engine's own trace.
//
// Three things are laid out here, all in the anatomy's own units:
//   darts   one per tool call made so far, kept after the step that made it;
//   tally   the tokens the local model has read and generated, as a bar;
//   bands   what two other configurations would have sent across the edge,
//           as thick as the tally is long for the same number of tokens.
import type { AgentState, CounterfactualSend } from "./types";

type Step = Pick<
  AgentState,
  "step" | "actionTool" | "actionsRequested" | "actionsRefused" | "promptTokensRead" | "tokensGenerated" | "tokensSentToCloud"
>;
type Send = Pick<CounterfactualSend, "label" | "lines" | "tokensSent">;

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface StackGeom {
  agent: Box;
  tools: Box;
  boundary: Box;
  cloud: Box;
  // The top of whatever sits under the tools row (the inference route).
  floorY: number;
}

export interface Dart {
  step: number;
  tool: string;
  allowed: boolean;
  y: number;
  startX: number;
  endX: number;
  current: boolean;
}

// More calls than this are summarised, not stacked.
export const MAX_DARTS = 8;
const ALLOWED_TOP = 5.2; // below the tools block's own label
const ALLOWED_GAP = 3;
const REFUSED_DROP = 1.8; // under the tools row, above the inference route
const REFUSED_GAP = 0.9;

interface Call {
  step: number;
  tool: string;
  allowed: boolean;
}

// Every tool call in the trace: a step where the request count went up. It
// was refused if the refusal count went up with it.
export function calls(trace: readonly Step[]): Call[] {
  const out: Call[] = [];
  trace.forEach((s, i) => {
    const before = i > 0 ? trace[i - 1] : null;
    if (s.actionsRequested > (before?.actionsRequested ?? 0)) {
      out.push({ step: s.step, tool: s.actionTool, allowed: s.actionsRefused === (before?.actionsRefused ?? 0) });
    }
  });
  return out;
}

// The darts drawn at `cursor`. Lanes are fixed by the whole trace, so a dart
// does not move when a later call arrives. Allowed calls stack inside the
// tools row and end on it; refused calls run under it and end on the edge of
// the desk.
export function darts(trace: readonly Step[], cursor: number, geom: StackGeom): Dart[] {
  const all = calls(trace).slice(0, MAX_DARTS);
  const allowed = all.filter((c) => c.allowed);
  const room = geom.tools.h - ALLOWED_TOP - 1.2;
  const gap = allowed.length > 1 ? Math.min(ALLOWED_GAP, room / (allowed.length - 1)) : 0;
  const here = trace[cursor]?.step ?? -1;
  let a = 0;
  let r = 0;
  const out: Dart[] = [];
  for (const c of all) {
    const y = c.allowed
      ? geom.tools.y + ALLOWED_TOP + gap * a++
      : Math.min(geom.floorY - 0.6, geom.tools.y + geom.tools.h + REFUSED_DROP + REFUSED_GAP * r++);
    if (c.step > here) continue;
    out.push({
      step: c.step,
      tool: c.tool,
      allowed: c.allowed,
      y,
      startX: geom.agent.x + geom.agent.w,
      endX: c.allowed ? geom.tools.x : geom.boundary.x,
      current: c.step === here,
    });
  }
  return out;
}

// Calls made by `cursor` that the stack has no lane for.
export function hiddenCalls(trace: readonly Step[], cursor: number): number {
  const here = trace[cursor]?.step ?? -1;
  return calls(trace).slice(MAX_DARTS).filter((c) => c.step <= here).length;
}

// The largest count drawn, so 29,400 tokens read on the desk and 29,400 sent
// across the line get the same length.
export function scaleTokens(trace: readonly Step[], sends: readonly Send[]): number {
  const last = trace[trace.length - 1];
  return Math.max(1, last?.promptTokensRead ?? 0, ...sends.map((s) => s.tokensSent));
}

// The desk's tally as two lengths: `lengthUnits` is what `maxTokens` draws as.
export function tallyBar(s: Pick<Step, "promptTokensRead" | "tokensGenerated">, maxTokens: number, lengthUnits: number) {
  const per = maxTokens > 0 ? lengthUnits / maxTokens : 0;
  return { read: s.promptTokensRead * per, generated: s.tokensGenerated * per };
}

// The counterfactual bands' thickness, on the tally's scale.
export function ghostBands(cf: readonly Send[], maxTokens: number, maxWidth: number): { label: string; width: number }[] {
  return cf.map((c) => ({ label: c.label, width: maxTokens > 0 ? (maxWidth * c.tokensSent) / maxTokens : 0 }));
}

// The bands appear with the first refusal and stay.
export function bandsVisible(trace: readonly Step[], cursor: number): boolean {
  return (trace[cursor]?.actionsRefused ?? 0) > 0;
}

export interface BandBox extends Box {
  label: string;
  lines: string[];
  tokens: number;
}

// Where each band sits: from the outer face of the edge of the desk to the far
// side of the hosted API, the first against the top and the rest stacked up
// from the bottom, which leaves the middle free for the block's own label.
export function bandBoxes(cf: readonly Send[], maxTokens: number, lengthUnits: number, geom: StackGeom): BandBox[] {
  const x = geom.boundary.x + geom.boundary.w;
  const w = geom.cloud.x + geom.cloud.w - x;
  const inset = 0.3;
  let bottom = geom.cloud.y + geom.cloud.h - inset;
  return ghostBands(cf, maxTokens, lengthUnits).map((b, i) => {
    const h = b.width;
    let y = geom.cloud.y + inset;
    if (i > 0) {
      bottom -= h;
      y = bottom;
      bottom -= inset;
    }
    return { x, y, w, h, label: b.label, lines: cf[i].lines, tokens: cf[i].tokensSent };
  });
}

const n = (x: number) => x.toLocaleString("en-US");

export function tallyText(s: Pick<Step, "promptTokensRead" | "tokensGenerated">): string {
  return `${n(s.promptTokensRead)} read · ${n(s.tokensGenerated)} generated`;
}

export function dartText(d: Pick<Dart, "tool" | "allowed">): string {
  return d.allowed ? `${d.tool} · allowed` : `${d.tool} refused at the edge, nothing sent`;
}

// What the marks say, for the map's long description.
export function recordSentence(trace: readonly Step[], cursor: number, sends: readonly Send[] | null): string {
  const s = trace[cursor];
  if (!s) return "";
  const made = calls(trace).filter((c) => c.step <= s.step);
  const parts = [
    made.length === 0
      ? "No tool call yet"
      : `Tool calls so far: ${made.map((c) => `${c.tool} ${c.allowed ? "allowed" : "refused at the edge of the desk"}`).join("; ")}`,
    `The local model has read ${n(s.promptTokensRead)} prompt tokens and generated ${n(s.tokensGenerated)}`,
    `${n(s.tokensSentToCloud)} tokens sent to a hosted model`,
  ];
  if (sends && bandsVisible(trace, cursor)) {
    parts.push(
      `Dashed, not sent: ${sends.map((c) => `${c.label}, ${n(c.tokensSent)} tokens would have crossed`).join("; ")}`,
    );
  }
  return `${parts.join(". ")}.`;
}

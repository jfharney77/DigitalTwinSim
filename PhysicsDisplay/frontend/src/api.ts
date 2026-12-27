import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  AlsResponse,
  ConstantsResponse,
  ContrastResponse,
  InputsResponse,
  Explain,
  GuidedScenario,
  HdrWindow,
  ModelPreset,
  PanelMap,
  ResponseMatrix,
  Scenario,
  SimResponse,
  ViewingResponse,
} from "./types";

const BASE = "/api";

// Prose-bearing requests carry the reader's current level; the backend
// resolves server-side (see backend/app/leveling.py).
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<PanelMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchHdrWindow(): Promise<HdrWindow> {
  const r = await apiFetch(url("/hdr-window"));
  if (!r.ok) throw new Error(`hdr-window ${r.status}`);
  return r.json();
}

export async function fetchConstants(): Promise<ConstantsResponse> {
  const r = await apiFetch(`${BASE}/constants`);
  if (!r.ok) throw new Error(`constants ${r.status}`);
  return r.json();
}

export async function fetchModelPresets(): Promise<ModelPreset[]> {
  const r = await apiFetch(`${BASE}/presets/models`);
  if (!r.ok) throw new Error(`presets ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<GuidedScenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchExplain(): Promise<Explain[]> {
  const r = await apiFetch(url("/explain"));
  if (!r.ok) throw new Error(`explain ${r.status}`);
  return r.json();
}

export async function simulate(scenario: Scenario): Promise<SimResponse> {
  const r = await apiFetch(`${BASE}/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`simulate ${r.status}`);
  return r.json();
}

export async function fetchLink(): Promise<Record<string, InputsResponse>> {
  const r = await apiFetch(`${BASE}/link`);
  if (!r.ok) throw new Error(`link ${r.status}`);
  return r.json();
}

export async function fetchAls(): Promise<AlsResponse> {
  const r = await apiFetch(`${BASE}/als`);
  if (!r.ok) throw new Error(`als ${r.status}`);
  return r.json();
}

export async function fetchContrast(): Promise<ContrastResponse> {
  const r = await apiFetch(`${BASE}/contrast`);
  if (!r.ok) throw new Error(`contrast ${r.status}`);
  return r.json();
}

export async function fetchViewing(): Promise<ViewingResponse> {
  const r = await apiFetch(`${BASE}/viewing`);
  if (!r.ok) throw new Error(`viewing ${r.status}`);
  return r.json();
}

// DCI-313: the VA class's response matrix in Dell's three settings.
export async function fetchResponse(): Promise<ResponseMatrix> {
  const r = await apiFetch(url("/response"));
  if (!r.ok) throw new Error(`response ${r.status}`);
  return r.json();
}

import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  BufferQuery,
  BufferReport,
  ConfigPreset,
  Explain,
  GuidedScenario,
  FabricMap,
  LaneHealthReport,
  LinkHealthReport,
  Scenario,
  SimResponse,
  WorkloadPreset,
} from "./types";

const BASE = "/api";

function url(path: string, extra = ""): string {
  return `${BASE}${path}?level=${getLevel()}${extra}`;
}

export async function fetchAnatomy(product: string): Promise<FabricMap> {
  const r = await apiFetch(url("/anatomy", `&product=${product}`));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchConfigPresets(): Promise<ConfigPreset[]> {
  const r = await apiFetch(`${BASE}/presets/configs`);
  if (!r.ok) throw new Error(`presets ${r.status}`);
  return r.json();
}

export async function fetchWorkloadPresets(): Promise<WorkloadPreset[]> {
  const r = await apiFetch(`${BASE}/presets/workloads`);
  if (!r.ok) throw new Error(`presets ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<GuidedScenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchIntro(): Promise<string> {
  const r = await apiFetch(url("/intro"));
  if (!r.ok) throw new Error(`intro ${r.status}`);
  return (await r.json()).text;
}

export async function fetchExplain(): Promise<Explain[]> {
  const r = await apiFetch(url("/explain"));
  if (!r.ok) throw new Error(`explain ${r.status}`);
  return r.json();
}

export async function fetchLinkHealth(): Promise<LinkHealthReport> {
  const r = await apiFetch(`${BASE}/linkhealth`);
  if (!r.ok) throw new Error(`linkhealth ${r.status}`);
  return r.json();
}

/** Seven synthetic lanes read from their lasers' diagnostics (DCI-348). */
export async function fetchLaneHealth(): Promise<LaneHealthReport> {
  const r = await apiFetch(url("/lanehealth"));
  if (!r.ok) throw new Error(`lanehealth ${r.status}`);
  return r.json();
}

/** Static slices against the dynamic threshold for one build (DCI-139). */
export async function fetchBuffer(query: BufferQuery): Promise<BufferReport> {
  const r = await apiFetch(`${BASE}/buffer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(query),
  });
  if (!r.ok) throw new Error(`buffer ${r.status}`);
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


export interface ProductMediaWire {
  name: string;
  tagline: string;
  kind: "photo" | "illustration";
  src?: string | null;
  shape?: string | null;
  credit: string;
  underlay?: string | null;
  caption?: string | null;
}

export async function fetchMedia(): Promise<Record<string, ProductMediaWire>> {
  const r = await apiFetch(`${BASE}/media`);
  if (!r.ok) throw new Error(`media ${r.status}`);
  return r.json();
}

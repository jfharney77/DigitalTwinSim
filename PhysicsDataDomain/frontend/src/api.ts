import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  Appliance,
  CleanResponse,
  CleanScenario,
  CleaningGuide,
  DatasetPreset,
  Explain,
  GuidedScenario,
  PipelineMap,
  Scenario,
  SimResponse,
} from "./types";

const BASE = "/api";

// Prose-bearing requests carry the reader's current level; the backend
// resolves server-side (see backend/app/leveling.py).
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<PipelineMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchAppliances(): Promise<Appliance[]> {
  const r = await apiFetch(`${BASE}/appliances`);
  if (!r.ok) throw new Error(`appliances ${r.status}`);
  return r.json();
}

export async function fetchDatasetPresets(): Promise<DatasetPreset[]> {
  const r = await apiFetch(`${BASE}/presets/datasets`);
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

// The cleaner on a schedule, with Retention Lock (DCI-294): a second trace
// beside /api/simulate, same engine, plus the per-day space ledger.
export async function fetchCleaning(): Promise<CleaningGuide> {
  const r = await apiFetch(url("/cleaning"));
  if (!r.ok) throw new Error(`cleaning ${r.status}`);
  return r.json();
}

export async function simulateCleaning(body: CleanScenario): Promise<CleanResponse> {
  const r = await apiFetch(`${BASE}/cleaning/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`cleaning simulate ${r.status}`);
  return r.json();
}

import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  ConfigPreset,
  ConstantsResponse,
  Explain,
  GuidedScenario,
  LeakRequest,
  LeakRun,
  LoopMap,
  NpshTables,
  Scenario,
  SimResponse,
  WorkloadPreset,
} from "./types";

const BASE = "/api";

// Prose-bearing requests carry the reader's current level; the backend
// resolves server-side (see backend/app/leveling.py).
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<LoopMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchConstants(): Promise<ConstantsResponse> {
  const r = await apiFetch(`${BASE}/constants`);
  if (!r.ok) throw new Error(`constants ${r.status}`);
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

export async function fetchExplain(): Promise<Explain[]> {
  const r = await apiFetch(url("/explain"));
  if (!r.ok) throw new Error(`explain ${r.status}`);
  return r.json();
}

export async function simulate(scenario: Scenario): Promise<SimResponse> {
  // Validation messages carry reading levels, so the run does too.
  const r = await apiFetch(url("/simulate"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`simulate ${r.status}`);
  return r.json();
}

// The leak bench (DCI-123): one day-scale run. The default request is the
// GET, so a static build answers it from a snapshot.
export async function runLeak(req: LeakRequest | null): Promise<LeakRun> {
  const r = req === null
    ? await apiFetch(`${BASE}/leak`)
    : await apiFetch(`${BASE}/leak`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
  if (!r.ok) throw new Error(`leak ${r.status}`);
  return r.json();
}

// Suction pressure and cavitation (DCI-318): constants and worked cases.
export async function fetchNpsh(): Promise<NpshTables> {
  const r = await apiFetch(`${BASE}/npsh`);
  if (!r.ok) throw new Error(`npsh ${r.status}`);
  return r.json();
}

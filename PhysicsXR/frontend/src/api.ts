import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  ChassisMap,
  ConfigPreset,
  ConstantsResponse,
  Explain,
  GuidedScenario,
  Scenario,
  SimResponse,
  SparesPlan,
  SparesSite,
  WorkloadPreset,
} from "./types";

const BASE = "/api";

// Prose-bearing requests carry the reader's current level; the backend
// resolves server-side (see backend/app/leveling.py).
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

// The XR7620 is drawn on its own map; the other platforms share the sled's.
export async function fetchAnatomy(platform?: string): Promise<ChassisMap> {
  const which = platform === "xr7620" ? "&platform=xr7620" : "";
  const r = await apiFetch(url("/anatomy") + which);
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
  const r = await apiFetch(`${BASE}/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`simulate ${r.status}`);
  return r.json();
}

// The spares kit (DCI-074). Only the build, the load and the site reach the
// planner: it reads the opening conditions and ignores a run's events.
export async function fetchSpares(
  scenario: Pick<Scenario, "config" | "workload" | "environment">,
  site: SparesSite,
): Promise<SparesPlan> {
  const r = await apiFetch(`${BASE}/spares`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      scenario: {
        config: scenario.config,
        workload: scenario.workload,
        environment: scenario.environment,
      },
      site,
    }),
  });
  if (!r.ok) throw new Error(`spares ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  CatalogCategory,
  SliceResponse,
  GpuAnatomy,
  PlanOptions,
  PlanResponse,
  RepartitionResponse,
  RunResponse,
  Scenario,
  ScenarioInfo,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<GpuAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces this twin can play. The first is the happy path; it is requested
// with no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "slice-and-fault";
export const POWER_SCENARIO = "shared-power-cap";
export const SCENARIO_IDS = [
  DEFAULT_SCENARIO,
  "uncontained-memory-error",
  POWER_SCENARIO,
];

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchSlice(
  scenario: string = DEFAULT_SCENARIO,
): Promise<SliceResponse> {
  const which =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/slice") + which);
  if (!r.ok) throw new Error(`slice ${r.status}`);
  return r.json();
}

export async function fetchCatalog(): Promise<CatalogCategory[]> {
  const r = await apiFetch(url("/catalog"));
  if (!r.ok) throw new Error(`catalog ${r.status}`);
  return r.json();
}

export async function fetchUseCases(): Promise<UseCase[]> {
  const r = await apiFetch(url("/usecases"));
  if (!r.ok) throw new Error(`usecases ${r.status}`);
  return r.json();
}

export async function fetchTour(): Promise<TourResponse> {
  const r = await apiFetch(url("/tour"));
  if (!r.ok) throw new Error(`tour ${r.status}`);
  return r.json();
}

// A reader's own partition through the same engine (the labs). Same
// endpoint as the trace, by POST; the GET above is unchanged.
export async function runSlice(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/slice"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`slice ${r.status}`);
  return r.json();
}

// The placement planner. GET is the profile table, the worked examples
// already computed and the scope notes; POST runs a reader's own list.
export async function fetchPlanOptions(): Promise<PlanOptions> {
  const r = await apiFetch(url("/plan"));
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

export async function postPlan(requests: string[]): Promise<PlanResponse> {
  const r = await apiFetch(url("/plan"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ requests }),
  });
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

// Repartition or wait (DCI-134): the option table, the notes beside it and
// the answer at every drain time the slider offers, all computed server-side.
export async function fetchRepartition(): Promise<RepartitionResponse> {
  const r = await apiFetch(url("/repartition"));
  if (!r.ok) throw new Error(`repartition ${r.status}`);
  return r.json();
}

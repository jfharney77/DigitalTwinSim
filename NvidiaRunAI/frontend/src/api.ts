import { getLevel } from "./level";
import type {
  CatalogCategory,
  PoolAnatomy,
  RunResponse,
  Scenario,
  ScheduleResponse,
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

export async function fetchAnatomy(): Promise<PoolAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces this twin can play. The first is the happy path; it is requested
// with no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "one-day";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "non-preemptible-over-quota"];

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchSchedule(
  scenario: string = DEFAULT_SCENARIO,
): Promise<ScheduleResponse> {
  const which =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/schedule") + which);
  if (!r.ok) throw new Error(`schedule ${r.status}`);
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

// A reader's own scenario through the same scheduler (the labs). Same
// endpoint as the trace, by POST; the GET above is unchanged.
export async function runSchedule(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/schedule"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`schedule ${r.status}`);
  return r.json();
}

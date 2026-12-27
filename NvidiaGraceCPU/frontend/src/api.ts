import { getLevel } from "./level";
import type {
  CapPlan,
  Capacity,
  Overlap,
  CatalogCategory,
  Counterfactual,
  NodeAnatomy,
  WattsResponse,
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

export async function fetchAnatomy(): Promise<NodeAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces this twin can play. The first is the happy path; it is requested
// with no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "fill-the-rack";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "memory-fault-on-module"];

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchWatts(
  scenario: string = DEFAULT_SCENARIO,
): Promise<WattsResponse> {
  const which =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/watts") + which);
  if (!r.ok) throw new Error(`watts ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

export async function fetchCapPlan(overlap: Overlap, m: string): Promise<CapPlan> {
  const r = await apiFetch(`${url("/capplan")}&overlap=${overlap}&m=${m}`);
  if (!r.ok) throw new Error(`capplan ${r.status}`);
  return r.json();
}

export async function fetchCapacity(dimmGb: string, wPerGb: string): Promise<Capacity> {
  const r = await apiFetch(`${url("/capacity")}&dimmGb=${dimmGb}&wPerGb=${wPerGb}`);
  if (!r.ok) throw new Error(`capacity ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  CatalogCategory,
  FabricAnatomy,
  FabricResponse,
  PlanResponse,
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

export async function fetchAnatomy(): Promise<FabricAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The upgrade trace, or a failure scenario served from the same endpoint.
// The default sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "upgrade";

export async function fetchFabric(scenario: string = DEFAULT_SCENARIO): Promise<FabricResponse> {
  const extra = scenario === DEFAULT_SCENARIO ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/pair") + extra);
  if (!r.ok) throw new Error(`pair ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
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

// DCI-378: the upgrade window at its default estimates. One request; the
// sensitivity rows are inside the answer, so the hosted build needs no engine.
export async function fetchPlan(): Promise<PlanResponse> {
  const r = await apiFetch(url("/plan"));
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

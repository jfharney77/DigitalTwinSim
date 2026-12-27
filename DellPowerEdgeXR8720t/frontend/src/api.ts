import { getLevel } from "./level";
import type {
  CagesResponse,
  CatalogCategory,
  CellSiteResponse,
  ReachResponse,
  ScenarioInfo,
  SledAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";
export const BASELINE = "baseline";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<SledAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The bring-up is requested without ?scenario=, exactly as before; a
// timing-loss scenario (DCI-144) adds it.
export async function fetchCellSite(
  scenario: string = BASELINE,
): Promise<CellSiteResponse> {
  const q =
    scenario === BASELINE ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/cellsite") + q);
  if (!r.ok) throw new Error(`cellsite ${r.status}`);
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

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchReach(): Promise<ReachResponse> {
  const r = await apiFetch(url("/reach"));
  if (!r.ok) throw new Error(`reach ${r.status}`);
  return r.json();
}

// DCI-311: numbers only, so no reading level.
export async function fetchCages(): Promise<CagesResponse> {
  const r = await apiFetch(`${BASE}/cages`);
  if (!r.ok) throw new Error(`cages ${r.status}`);
  return r.json();
}

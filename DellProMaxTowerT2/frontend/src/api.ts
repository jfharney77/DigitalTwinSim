import { getLevel } from "./level";
import type {
  BudgetResponse,
  CatalogCategory,
  EnergyResponse,
  Scenario,
  SpikesResponse,
  T1Response,
  TowerAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse, TurboData } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<TowerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The fitted build is requested without ?scenario=, as before scenarios.
export const FITTED = "fitted";

export async function fetchBudget(scenario = FITTED): Promise<BudgetResponse> {
  const query = scenario === FITTED ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/budget") + query);
  if (!r.ok) throw new Error(`budget ${r.status}`);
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

// The processor's first two minutes (DCI-173). Separate from the power trace.
export async function fetchTurbo(mode: string): Promise<TurboData> {
  const r = await apiFetch(`${url("/turbo")}&mode=${mode}`);
  if (!r.ok) throw new Error(`turbo ${r.status}`);
  return r.json();
}

// What spare supply headroom costs, for one build. The hours stay in the
// browser, so a hosted build only needs one answer per build and level.
export async function fetchEnergy(cpu: string, gpu: string): Promise<EnergyResponse> {
  const r = await apiFetch(`${url("/energy")}&cpu=${cpu}&gpu=${gpu}`);
  if (!r.ok) throw new Error(`energy ${r.status}`);
  return r.json();
}

// Spikes and the trip curve (DCI-273). Separate from the power trace.
export async function fetchSpikes(): Promise<SpikesResponse> {
  const r = await apiFetch(url("/spikes"));
  if (!r.ok) throw new Error(`spikes ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// The Pro Precision 7 T1 (DCI-297). enforce=true is the opt-in turbo clamp.
export async function fetchT1(enforce: boolean): Promise<T1Response> {
  const r = await apiFetch(url("/t1") + (enforce ? "&enforce=true" : ""));
  if (!r.ok) throw new Error(`t1 ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  CatalogCategory,
  AirflowResponse,
  FanCurveResponse,
  Scenario,
  SupplyResponse,
  TowerAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

export const SESSION = "session"; // backend engine.SESSION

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

// The normal session is requested without ?scenario=, as before scenarios.
export async function fetchAirflow(scenario = SESSION): Promise<AirflowResponse> {
  const query = scenario === SESSION ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/airflow") + query);
  if (!r.ok) throw new Error(`airflow ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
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

// DCI-309: the same case with fan curves and filling filters.
export async function fetchFanCurves(): Promise<FanCurveResponse> {
  const r = await apiFetch(url("/fancurves"));
  if (!r.ok) throw new Error(`fancurves ${r.status}`);
  return r.json();
}

// DCI-333: the supply against the card's millisecond spikes.
export async function fetchSupply(): Promise<SupplyResponse> {
  const r = await apiFetch(url("/supply"));
  if (!r.ok) throw new Error(`supply ${r.status}`);
  return r.json();
}

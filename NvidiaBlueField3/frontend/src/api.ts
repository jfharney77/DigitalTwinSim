import { getLevel } from "./level";
import type {
  CatalogCategory,
  DataPathData,
  TenantResponse,
  DpuAnatomy,
  Scenario,
  SlowPathData,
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

export async function fetchAnatomy(): Promise<DpuAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The happy path is requested without a scenario parameter, so its URL is
// what it was before scenarios existed.
export async function fetchTenant(scenario = "healthy"): Promise<TenantResponse> {
  const q = scenario === "healthy" ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/tenant") + q);
  if (!r.ok) throw new Error(`tenant ${r.status}`);
  return r.json();
}

export async function fetchSlowPath(): Promise<SlowPathData> {
  const r = await apiFetch(url("/slowpath"));
  if (!r.ok) throw new Error(`slowpath ${r.status}`);
  return r.json();
}

export async function fetchDataPath(): Promise<DataPathData> {
  const r = await apiFetch(url("/datapath"));
  if (!r.ok) throw new Error(`datapath ${r.status}`);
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

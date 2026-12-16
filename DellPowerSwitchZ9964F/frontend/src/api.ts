import { getLevel } from "./level";
import type {
  Counterfactual,
  CatalogCategory,
  FabricAnatomy,
  FabricResponse,
  ReliabilityResponse,
  ThermalResponse,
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

export async function fetchFabric(): Promise<FabricResponse> {
  const r = await apiFetch(url("/fabric"));
  if (!r.ok) throw new Error(`fabric ${r.status}`);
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

// DCI-158: the optics and fan-wall model. Carries no leveled prose.
export async function fetchThermal(): Promise<ThermalResponse> {
  const r = await apiFetch(`${BASE}/thermal`);
  if (!r.ok) throw new Error(`thermal ${r.status}`);
  return r.json();
}

// TI-063: part counts read as failures. Its prose is leveled.
export async function fetchReliability(): Promise<ReliabilityResponse> {
  const r = await apiFetch(url("/reliability"));
  if (!r.ok) throw new Error(`reliability ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  Counterfactual,
  CatalogCategory,
  ObjectAnatomy,
  ObjectResponse,
  ReadTailResponse,
  ReclaimResponse,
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

export async function fetchAnatomy(): Promise<ObjectAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchObject(): Promise<ObjectResponse> {
  const r = await apiFetch(url("/object"));
  if (!r.ok) throw new Error(`object ${r.status}`);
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

// DCI-138: the read-tail panel's grid. Carries no leveled prose.
export async function fetchReadTail(): Promise<ReadTailResponse> {
  const r = await apiFetch(`${BASE}/readtail`);
  if (!r.ok) throw new Error(`readtail ${r.status}`);
  return r.json();
}

// TI-130: what deleting objects gives back. Carries no leveled prose.
export async function fetchReclaim(): Promise<ReclaimResponse> {
  const r = await apiFetch(`${BASE}/reclaim`);
  if (!r.ok) throw new Error(`reclaim ${r.status}`);
  return r.json();
}

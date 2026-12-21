import { getLevel } from "./level";
import type {
  AgentResponse,
  CapacityResponse,
  CatalogCategory,
  CrossingsResponse,
  StackAnatomy,
  TraversalAttempt,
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

export async function fetchAnatomy(): Promise<StackAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchAgent(): Promise<AgentResponse> {
  const r = await apiFetch(url("/agent"));
  if (!r.ok) throw new Error(`agent ${r.status}`);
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

export async function fetchCapacity(): Promise<CapacityResponse> {
  const r = await apiFetch(url("/capacity"));
  if (!r.ok) throw new Error(`capacity ${r.status}`);
  return r.json();
}

export async function fetchTraversal(): Promise<TraversalAttempt> {
  const r = await apiFetch(url("/traversal"));
  if (!r.ok) throw new Error(`traversal ${r.status}`);
  return r.json();
}

// DCI-301. No parameters, so a hosted copy with no backend answers it.
export async function fetchCrossings(): Promise<CrossingsResponse> {
  const r = await apiFetch(url("/crossings"));
  if (!r.ok) throw new Error(`crossings ${r.status}`);
  return r.json();
}

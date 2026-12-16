import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  ContextResponse,
  DeviceAnatomy,
  FitResponse,
  InferenceResponse,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<DeviceAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchInference(): Promise<InferenceResponse> {
  const r = await apiFetch(url("/inference"));
  if (!r.ok) throw new Error(`inference ${r.status}`);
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

export async function fetchContext(): Promise<ContextResponse> {
  const r = await apiFetch(url("/context"));
  if (!r.ok) throw new Error(`context ${r.status}`);
  return r.json();
}

export async function fetchFit(): Promise<FitResponse> {
  const r = await apiFetch(url("/fit"));
  if (!r.ok) throw new Error(`fit ${r.status}`);
  return r.json();
}

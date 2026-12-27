import { getLevel } from "./level";
import type {
  Counterfactual,
  CatalogCategory,
  UpdateWindowResponse,
  HistoryResponse,
  PlatformAnatomy,
  PolicyResponse,
  UseCase,
  WeekResponse,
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

export async function fetchAnatomy(): Promise<PlatformAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchPolicy(): Promise<PolicyResponse> {
  const r = await apiFetch(url("/policy"));
  if (!r.ok) throw new Error(`policy ${r.status}`);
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

export async function fetchUpdateWindow(overlapMin: number): Promise<UpdateWindowResponse> {
  // No overlap sends no parameter, so a static snapshot answers it.
  const extra = overlapMin === 0 ? "" : `&overlap_min=${overlapMin}`;
  const r = await apiFetch(url("/update-window") + extra);
  if (!r.ok) throw new Error(`update-window ${r.status}`);
  return r.json();
}

export async function fetchHistory(): Promise<HistoryResponse> {
  const r = await apiFetch(url("/history"));
  if (!r.ok) throw new Error(`history ${r.status}`);
  return r.json();
}

// DCI-373. The panel sends no parameters, so a static snapshot answers it.
export async function fetchWeek(): Promise<WeekResponse> {
  const r = await apiFetch(url("/week"));
  if (!r.ok) throw new Error(`week ${r.status}`);
  return r.json();
}

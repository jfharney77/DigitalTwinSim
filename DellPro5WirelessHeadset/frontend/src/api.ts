import { getLevel } from "./level";
import type {
  CatalogCategory,
  HeadsetAnatomy,
  PackResponse,
  PlanResponse,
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

export async function fetchAnatomy(): Promise<HeadsetAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchPack(): Promise<PackResponse> {
  const r = await apiFetch(url("/pack"));
  if (!r.ok) throw new Error(`pack ${r.status}`);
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

// The planner's constants and prose for the default week. Other weeks are
// summed on the page (packPlan.ts), so the sliders answer on the static site.
export async function fetchPlan(): Promise<PlanResponse> {
  const r = await apiFetch(url("/plan"));
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

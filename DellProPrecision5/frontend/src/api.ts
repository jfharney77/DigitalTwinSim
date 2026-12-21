import { getLevel } from "./level";
import type {
  CatalogCategory,
  FitResponse,
  MemSpeedResponse,
  UpgradeResponse,
  LaptopAnatomy,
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

export async function fetchAnatomy(): Promise<LaptopAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchUpgrade(): Promise<UpgradeResponse> {
  const r = await apiFetch(url("/upgrade"));
  if (!r.ok) throw new Error(`upgrade ${r.status}`);
  return r.json();
}

export async function fetchFit(): Promise<FitResponse> {
  const r = await apiFetch(url("/fit"));
  if (!r.ok) throw new Error(`fit ${r.status}`);
  return r.json();
}

export async function fetchMemSpeed(): Promise<MemSpeedResponse> {
  const r = await apiFetch(url("/memspeed"));
  if (!r.ok) throw new Error(`memspeed ${r.status}`);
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

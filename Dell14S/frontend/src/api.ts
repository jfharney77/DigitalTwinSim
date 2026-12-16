import { getLevel } from "./level";
import { configId, DEFAULT_CONFIG, type Config } from "./config";
import type {
  CatalogCategory,
  CompareResponse,
  DayResponse,
  LaptopAnatomy,
  MixResponse,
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

// The default configuration's URL carries no config parameter.
export async function fetchDay(config: Config = DEFAULT_CONFIG): Promise<DayResponse> {
  const id = configId(config);
  const q = id === configId(DEFAULT_CONFIG) ? "" : `&config=${id}`;
  const r = await apiFetch(url("/day") + q);
  if (!r.ok) throw new Error(`day ${r.status}`);
  return r.json();
}

export async function fetchCompare(): Promise<CompareResponse> {
  const r = await apiFetch(url("/claims"));
  if (!r.ok) throw new Error(`claims ${r.status}`);
  return r.json();
}

export async function fetchMix(): Promise<MixResponse> {
  const r = await apiFetch(url("/mix"));
  if (!r.ok) throw new Error(`mix ${r.status}`);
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

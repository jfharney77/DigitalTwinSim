import { getLevel } from "./level";
import type {
  CatalogCategory,
  ChannelResponse,
  LaptopAnatomy,
  LayoutsResponse,
  Scenario,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

export const AS_SOLD = "as-sold";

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

// The build as sold is requested without ?scenario=.
export async function fetchChannels(scenario = AS_SOLD): Promise<ChannelResponse> {
  const q = scenario === AS_SOLD ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/channels") + q);
  if (!r.ok) throw new Error(`channels ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchLayouts(): Promise<LayoutsResponse> {
  const r = await apiFetch(url("/layouts"));
  if (!r.ok) throw new Error(`layouts ${r.status}`);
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

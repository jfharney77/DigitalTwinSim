import { getLevel } from "./level";
import type {
  CatalogCategory,
  BudgetResponse,
  CoolerSetting,
  RailSetting,
  TowerAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse, TurboData } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<TowerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchBudget(
  cooler: CoolerSetting = "125",
  rail: RailSetting = "one-rail",
): Promise<BudgetResponse> {
  const r = await apiFetch(`${url("/budget")}&cooler=${cooler}&rail=${rail}`);
  if (!r.ok) throw new Error(`budget ${r.status}`);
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

// The processor's first five minutes (DCI-173). Separate from the power trace.
export async function fetchTurbo(): Promise<TurboData> {
  const r = await apiFetch(url("/turbo"));
  if (!r.ok) throw new Error(`turbo ${r.status}`);
  return r.json();
}

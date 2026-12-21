import { getLevel } from "./level";
import type {
  AddressesResponse,
  CatalogCategory,
  ReplaceResponse,
  ChassisAnatomy,
  ScenarioInfo,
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

export async function fetchAnatomy(): Promise<ChassisAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export const BASELINE = "replacement";
export const SWAP = "test-by-swapping";

// The replacement is requested without ?scenario=, exactly as before.
export async function fetchReplace(scenario: string = BASELINE): Promise<ReplaceResponse> {
  const q = scenario === BASELINE ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/replace") + q);
  if (!r.ok) throw new Error(`replace ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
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

// DCI-306: addresses only, so no reading level.
export async function fetchAddresses(): Promise<AddressesResponse> {
  const r = await apiFetch(`${BASE}/addresses`);
  if (!r.ok) throw new Error(`addresses ${r.status}`);
  return r.json();
}

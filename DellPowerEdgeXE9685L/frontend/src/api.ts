import { getLevel } from "./level";
import type {
  CatalogCategory,
  PowerOnResponse,
  ScenarioInfo,
  ServerAnatomy,
  SupplyResponse,
  SweepResponse,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { supplyQuery } from "./supplyChart";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export const BASELINE = "power-on";

// The power-on is requested without ?scenario=, exactly as before.
export async function fetchPowerOn(scenario: string = BASELINE): Promise<PowerOnResponse> {
  const q = scenario === BASELINE ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/poweron") + q);
  if (!r.ok) throw new Error(`poweron ${r.status}`);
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

export async function fetchSweep(): Promise<SweepResponse> {
  const r = await apiFetch(url("/sweep"));
  if (!r.ok) throw new Error(`sweep ${r.status}`);
  return r.json();
}

// How warm the coolant can be (DCI-383). The default view sends only the
// level, which is the request a static build holds a snapshot of.
export async function fetchSupply(
  supplyC: number,
  foul: number,
  layout: string,
  cap: boolean,
): Promise<SupplyResponse> {
  const r = await apiFetch(url("/supply") + supplyQuery(supplyC, foul, layout, cap));
  if (!r.ok) throw new Error(`supply ${r.status}`);
  return r.json();
}

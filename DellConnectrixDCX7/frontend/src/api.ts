import { getLevel } from "./level";
import type {
  CatalogCategory,
  FabricAnatomy,
  FabricResponse,
  RscnModel,
  RungsResponse,
  SlowDrainResponse,
  UseCase,
  ZoningPlanResponse,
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

export async function fetchAnatomy(): Promise<FabricAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchFabric(): Promise<FabricResponse> {
  const r = await apiFetch(url("/fabric"));
  if (!r.ok) throw new Error(`fabric ${r.status}`);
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

// The credit-flow model of the last three steps (DCI-148). The constant model
// above stays what the trace page plays; this feeds the comparison panel.
export async function fetchSlowDrain(scenario: "slow" | "stuck"): Promise<SlowDrainResponse> {
  const r = await apiFetch(`${BASE}/slowdrain?level=${getLevel()}&scenario=${scenario}`);
  if (!r.ok) throw new Error(`slowdrain ${r.status}`);
  return r.json();
}

// The zoning planner (TI-056). The default style and size are left off the
// query, and the one other size is the example static hosting snapshots.
export async function fetchZoning(style: string, large: boolean): Promise<ZoningPlanResponse> {
  const q = (style === "today" ? "" : `&style=${style}`) + (large ? "&hosts=64&targets=4" : "");
  const r = await apiFetch(`${BASE}/zoning?level=${getLevel()}${q}`);
  if (!r.ok) throw new Error(`zoning ${r.status}`);
  return r.json();
}

// The login ladder (DCI-321): each device's rung, address and directory, by phase.
export async function fetchRungs(): Promise<RungsResponse> {
  const r = await apiFetch(url("/rungs"));
  if (!r.ok) throw new Error(`rungs ${r.status}`);
  return r.json();
}

// The boot storm by zoning style (DCI-324). The default size is left off the
// query; the other sizes are the ones static.json lists.
export const STORM_HOSTS = [8, 16, 32, 64, 128, 192, 256, 320];
export const STORM_DEFAULT = 320;

export async function fetchRscn(hosts: number): Promise<RscnModel> {
  const q = hosts === STORM_DEFAULT ? "" : `&storm_hosts=${hosts}`;
  const r = await apiFetch(`${BASE}/rscn?level=${getLevel()}${q}`);
  if (!r.ok) throw new Error(`rscn ${r.status}`);
  return r.json();
}

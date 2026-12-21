import { getLevel } from "./level";
import type {
  CatalogCategory,
  ClusterAnatomy,
  ExpandResponse,
  HealResponse,
  MovePlanResponse,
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

export async function fetchAnatomy(): Promise<ClusterAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace. With no scenario this is the three-node expansion; the id of
// the counterfactual comes from /api/scenarios, never from a constant here.
export async function fetchExpand(scenario?: string | null): Promise<ExpandResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(`${url("/expand")}${extra}`);
  if (!r.ok) throw new Error(`expand ${r.status}`);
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

// The heal line on every step of a trace: how full each pool may be and
// still re-protect a lost node. Its own route; the trace carries none of it.
export async function fetchHeal(scenario?: string | null): Promise<HealResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(`${url("/heal")}${extra}`);
  if (!r.ok) throw new Error(`heal ${r.status}`);
  return r.json();
}

// The move planner. The hosted build holds a snapshot for each start hour
// and target the page offers (frontend/static.json), so the page offers no
// others.
export async function fetchMovePlan(start: number, target: number): Promise<MovePlanResponse> {
  const r = await apiFetch(`${url("/move-plan")}&start=${start}&target=${target}`);
  if (!r.ok) throw new Error(`move-plan ${r.status}`);
  return r.json();
}

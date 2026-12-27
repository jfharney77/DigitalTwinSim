import { getLevel } from "./level";
import type {
  CatalogCategory,
  ClusterAnatomy,
  ExtendResponse,
  FailoverResponse,
  ScenarioInfo,
  ScheduleResponse,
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

export async function fetchExtend(): Promise<ExtendResponse> {
  const r = await apiFetch(url("/extend"));
  if (!r.ok) throw new Error(`extend ${r.status}`);
  return r.json();
}

export const DEFAULT_DAYS = 3;

export async function fetchFailover(scenario: string, days: number): Promise<FailoverResponse> {
  const extra = days === DEFAULT_DAYS ? "" : `&days=${days}`;
  const r = await apiFetch(`${url("/extend")}&scenario=${encodeURIComponent(scenario)}${extra}`);
  if (!r.ok) throw new Error(`scenario ${scenario}: ${r.status}`);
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

export async function fetchSchedule(fixedMinutes: number, businessShare: number): Promise<ScheduleResponse> {
  // The default assumptions are asked for without parameters, so a static
  // snapshot of this site answers them without running Python.
  const extra =
    (fixedMinutes === 5 ? "" : `&fixed_minutes=${fixedMinutes}`) +
    (businessShare === 0.8 ? "" : `&business_share=${businessShare}`);
  const r = await apiFetch(url("/schedule") + extra);
  if (!r.ok) throw new Error(`schedule ${r.status}`);
  return r.json();
}

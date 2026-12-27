import { getLevel } from "./level";
import type {
  CatalogCategory,
  FixedShareResponse,
  PacingResponse,
  PixelsResponse,
  PipelineAnatomy,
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

export async function fetchAnatomy(): Promise<PipelineAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces this twin can play. The first is the happy path; it is requested
// with no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "one-second";
export const FIXED_SHARE_SCENARIO = "fixed-share";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "input-starved", FIXED_SHARE_SCENARIO];

export async function fetchFixedShare(): Promise<FixedShareResponse> {
  const r = await apiFetch(url("/fixedshare"));
  if (!r.ok) throw new Error(`fixedshare ${r.status}`);
  return r.json();
}

export async function fetchPacing(): Promise<PacingResponse> {
  const r = await apiFetch(url("/pacing"));
  if (!r.ok) throw new Error(`pacing ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchPixels(
  scenario: string = DEFAULT_SCENARIO,
): Promise<PixelsResponse> {
  const which =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/pixels") + which);
  if (!r.ok) throw new Error(`pixels ${r.status}`);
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

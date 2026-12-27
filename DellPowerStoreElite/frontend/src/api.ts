import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import { DEFAULT_SCENARIO } from "./scenarioHash";
import type {
  CatalogCategory,
  ChassisAnatomy,
  JoinResponse,
  PaceResponse,
  ScenarioInfo,
  UseCase,
} from "./types";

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

// The join trace, or the paced-copy scenario from the same endpoint, with the
// copy's share of the prior array (null: the floor's cap). The default
// scenario sends no parameter, so that request is unchanged.
export async function fetchJoin(
  scenario: string = DEFAULT_SCENARIO,
  share: number | null = null,
): Promise<JoinResponse> {
  const extra =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}${share === null ? "" : `&share=${share}`}`;
  const r = await apiFetch(url("/join") + extra);
  if (!r.ok) throw new Error(`join ${r.status}`);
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

export async function fetchPace(): Promise<PaceResponse> {
  const r = await apiFetch(url("/pace"));
  if (!r.ok) throw new Error(`pace ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

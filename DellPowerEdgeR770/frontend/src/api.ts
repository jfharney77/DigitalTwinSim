import { getLevel } from "./level";
import type {
  CatalogCategory,
  PowerOnResponse,
  ScenarioInfo,
  TrainingResponse,
  NodeAnatomy,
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

export async function fetchAnatomy(): Promise<NodeAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export const DEFAULT_SCENARIO = "power-on";

// The memory fitted, which sets the training step's length (DCI-260).
export interface MemoryBuild {
  dimms: number;
  ranks: number;
  warm: boolean; // reuse saved training results
}

// The default sends no parameter, so that request is unchanged. A repair
// trace has no memory choice; callers pass no build with one.
export async function fetchPowerOn(
  scenario: string = DEFAULT_SCENARIO,
  build: MemoryBuild | null = null,
): Promise<PowerOnResponse> {
  const extra =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const memory = build
    ? `&dimms=${build.dimms}&ranks=${build.ranks}&warm=${build.warm ? 1 : 0}`
    : "";
  const r = await apiFetch(url("/poweron") + extra + memory);
  if (!r.ok) throw new Error(`poweron ${r.status}`);
  return r.json();
}

export async function fetchTraining(): Promise<TrainingResponse> {
  const r = await apiFetch(`${BASE}/training`);
  if (!r.ok) throw new Error(`training ${r.status}`);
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

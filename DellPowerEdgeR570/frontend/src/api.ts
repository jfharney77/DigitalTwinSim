import { getLevel } from "./level";
import type {
  BoundsResponse,
  CatalogCategory,
  PackResponse,
  ScenarioInfo,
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

// The trace. No scenario means the backend's default; a scenario id is one
// that GET /api/scenarios listed.
export async function fetchPack(scenario: string | null): Promise<PackResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(url("/pack") + extra);
  if (!r.ok) throw new Error(`pack ${r.status}`);
  return r.json();
}

// The lower bound on every scenario's server count, in one answer.
export async function fetchBounds(): Promise<BoundsResponse> {
  const r = await apiFetch(url("/bounds"));
  if (!r.ok) throw new Error(`bounds ${r.status}`);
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

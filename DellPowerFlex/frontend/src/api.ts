import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  ClusterAnatomy,
  ClusterResponse,
  ProtectionResponse,
  Scenario,
  UseCase,
} from "./types";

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

export const HAPPY_SCENARIO = "node-loss";

export async function fetchCluster(scenario: string, fill: string): Promise<ClusterResponse> {
  // The default trace is asked for exactly as before scenarios existed.
  const extra =
    scenario === HAPPY_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}&fill=${fill}`;
  const r = await apiFetch(url("/cluster") + extra);
  if (!r.ok) throw new Error(`cluster ${r.status}`);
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

// DCI-114: one node failure under mirroring, 2+2 and 8+2. No leveled prose.
export async function fetchProtection(nodes: number): Promise<ProtectionResponse> {
  const r = await apiFetch(`${BASE}/protection?nodes=${nodes}`);
  if (!r.ok) throw new Error(`protection ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

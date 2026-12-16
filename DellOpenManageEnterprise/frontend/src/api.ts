import { getLevel } from "./level";
import type {
  CatalogCategory,
  ConsoleAnatomy,
  BaselineResponse,
  Canary,
  CanaryRequest,
  Plan,
  PlanRequest,
  Staleness,
  StalenessRequest,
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

export async function fetchAnatomy(): Promise<ConsoleAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchBaseline(): Promise<BaselineResponse> {
  const r = await apiFetch(url("/baseline"));
  if (!r.ok) throw new Error(`baseline ${r.status}`);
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

// The maintenance-window planner. A POST, so the hosted build answers it with
// the same engine under Pyodide; the default body is prebaked (static.json).
export async function fetchPlan(req: PlanRequest): Promise<Plan> {
  const r = await apiFetch(`${BASE}/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

// Staleness of the compliance view. A POST, so the hosted build answers any
// control position with the same code; the default body is prebaked.
export async function fetchStaleness(req: StalenessRequest): Promise<Staleness> {
  const r = await apiFetch(`${BASE}/staleness`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`staleness ${r.status}`);
  return r.json();
}

// What a canary can catch. A POST for the same reason as the two above.
export async function fetchCanary(req: CanaryRequest): Promise<Canary> {
  const r = await apiFetch(`${BASE}/canary`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`canary ${r.status}`);
  return r.json();
}

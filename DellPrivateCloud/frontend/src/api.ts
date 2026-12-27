import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  CloudAnatomy,
  CloudResponse,
  PlanInputs,
  PlanResponse,
  UseCase,
  CutoverResponse,
  WaveInputs,
  WaveResponse,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend resolves
// the prose server-side and returns plain strings, so the wire types are
// unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<CloudAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchCloud(): Promise<CloudResponse> {
  const r = await apiFetch(url("/cloud"));
  if (!r.ok) throw new Error(`cloud ${r.status}`);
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

// The growth planner carries no leveled prose, so no ?level=. With no body it
// is the default plan; with one, the reader's own rates (run in the browser by
// the real planner.py on the hosted site).
export async function fetchPlan(inputs?: PlanInputs): Promise<PlanResponse> {
  const r = await apiFetch(
    `${BASE}/plan`,
    inputs
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(inputs),
        }
      : undefined,
  );
  if (!r.ok) throw new Error(`plan ${r.status}`);
  return r.json();
}

// The wave planner. With no body it is the default plan; with one, the
// reader's own figures.
export async function fetchWaves(inputs?: WaveInputs): Promise<WaveResponse> {
  const r = await apiFetch(
    url("/waves"),
    inputs
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(inputs),
        }
      : undefined,
  );
  if (!r.ok) throw new Error(`waves ${r.status}`);
  return r.json();
}

// The cutover planner (DCI-329): the switch step's restarts as waves.
export async function fetchCutover(): Promise<CutoverResponse> {
  const r = await apiFetch(url("/cutover"));
  if (!r.ok) throw new Error(`cutover ${r.status}`);
  return r.json();
}

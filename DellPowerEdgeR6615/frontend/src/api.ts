import { getLevel } from "./level";
import type {
  BoardRequest,
  BoardVerdict,
  CatalogCategory,
  Contrast,
  Options,
  PopulateResponse,
  ScenarioInfo,
  ServerAnatomy,
  ThermalMatrix,
  ThermalRequest,
  ThermalVerdict,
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

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces are GETs, so the hosted static build answers them from a
// snapshot. A reader's own board is a POST: the static build answers that
// with the engine itself (docs/STATIC_HOSTING.md).
export const STORY_SCENARIO = "one-size";

export async function fetchPopulate(scenario: string): Promise<PopulateResponse> {
  // The story sends no parameter, so its request is the plain one.
  const extra = scenario === STORY_SCENARIO ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/populate") + extra);
  if (!r.ok) throw new Error(`populate ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchBoard(board: BoardRequest): Promise<BoardVerdict> {
  const r = await apiFetch(`${BASE}/board`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(board),
  });
  if (!r.ok) throw new Error(`board ${r.status}`);
  return r.json();
}

export async function fetchThermalMatrix(): Promise<ThermalMatrix> {
  const r = await apiFetch(url("/thermal"));
  if (!r.ok) throw new Error(`thermal ${r.status}`);
  return r.json();
}

export async function fetchThermal(build: ThermalRequest): Promise<ThermalVerdict> {
  const r = await apiFetch(`${BASE}/thermal`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(build),
  });
  if (!r.ok) throw new Error(`thermal ${r.status}`);
  return r.json();
}

export async function fetchContrast(): Promise<Contrast> {
  const r = await apiFetch(`${BASE}/contrast`);
  if (!r.ok) throw new Error(`contrast ${r.status}`);
  return r.json();
}

export async function fetchOptions(): Promise<Options> {
  const r = await apiFetch(`${BASE}/options`);
  if (!r.ok) throw new Error(`options ${r.status}`);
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

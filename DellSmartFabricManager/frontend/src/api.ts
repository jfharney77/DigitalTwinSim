import { getLevel } from "./level";
import type {
  CatalogCategory,
  DriftPolicy,
  DriftResponse,
  ScenarioInfo,
  FabricAnatomy,
  IntentResponse,
  MapNotes,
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

export async function fetchAnatomy(): Promise<FabricAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchIntent(): Promise<IntentResponse> {
  const r = await apiFetch(url("/intent"));
  if (!r.ok) throw new Error(`intent ${r.status}`);
  return r.json();
}

export async function fetchDrift(
  scenario: string,
  policy: DriftPolicy,
): Promise<DriftResponse> {
  const r = await apiFetch(
    `${url("/intent")}&scenario=${encodeURIComponent(scenario)}&policy=${policy}`,
  );
  if (!r.ok) throw new Error(`scenario ${r.status}`);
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

export async function fetchMapNotes(): Promise<MapNotes> {
  const r = await apiFetch(url("/mapnotes"));
  if (!r.ok) throw new Error(`mapnotes ${r.status}`);
  return r.json();
}

import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  CollectiveResponse,
  CreditLoopResponse,
  FabricAnatomy,
  FabricResponse,
  ScenarioInfo,
  UseCase,
} from "./types";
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

export async function fetchFabric(scenario?: string | null): Promise<FabricResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(url("/fabric") + extra);
  if (!r.ok) throw new Error(`fabric ${r.status}`);
  return r.json();
}

export async function fetchCatalog(): Promise<CatalogCategory[]> {
  const r = await apiFetch(url("/catalog"));
  if (!r.ok) throw new Error(`catalog ${r.status}`);
  return r.json();
}

export async function fetchCreditLoop(): Promise<CreditLoopResponse> {
  const r = await apiFetch(url("/creditloop"));
  if (!r.ok) throw new Error(`creditloop ${r.status}`);
  return r.json();
}

export async function fetchCollective(): Promise<CollectiveResponse> {
  const r = await apiFetch(url("/collective"));
  if (!r.ok) throw new Error(`collective ${r.status}`);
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

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  ScenarioInfo,
  CatalogCategory,
  ConnectorReport,
  PowerResponse,
  CardAnatomy,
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

export async function fetchAnatomy(): Promise<CardAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace, or a failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "fully-seated";
export const SCENARIO_IDS = [
  DEFAULT_SCENARIO,
  "half-seated-connector",
  "psu-rides-through",
  "psu-trip",
];

export async function fetchPower(
  scenario: string = DEFAULT_SCENARIO,
): Promise<PowerResponse> {
  const query =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/power") + query);
  if (!r.ok) throw new Error(`power ${r.status}`);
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

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchConnector(): Promise<ConnectorReport> {
  const r = await apiFetch(url("/connector"));
  if (!r.ok) throw new Error(`connector ${r.status}`);
  return r.json();
}

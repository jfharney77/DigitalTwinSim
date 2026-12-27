import { getLevel } from "./level";
import type {
  ScenarioInfo,
  CatalogCategory,
  DriveResponse,
  HoldCostResponse,
  VehicleAnatomy,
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

export async function fetchAnatomy(): Promise<VehicleAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace this twin plays by default, and the id the backend lists it under.
export const DEFAULT_SCENARIO = "drive";

// The scenario that takes an arbiting rule, and the rule when none is chosen.
export const WRONG_SCENARIO = "silent-wrong-answer";
export const NO_RULE = "none";

// The trace, or the failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export async function fetchDrive(
  scenario: string = DEFAULT_SCENARIO,
  rule: string = NO_RULE,
): Promise<DriveResponse> {
  const extra =
    (scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`) +
    (scenario === WRONG_SCENARIO && rule !== NO_RULE
      ? `&rule=${encodeURIComponent(rule)}`
      : "");
  const r = await apiFetch(url("/drive") + extra);
  if (!r.ok) throw new Error(`drive ${r.status}`);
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

// What the trace's command hold costs in four manoeuvres (DCI-354).
export async function fetchHoldCost(): Promise<HoldCostResponse> {
  const r = await apiFetch(url("/holdcost"));
  if (!r.ok) throw new Error(`holdcost ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  ScenarioInfo,
  Counterfactual,
  CatalogCategory,
  PowerPathResponse,
  PathAnatomy,
  RunResponse,
  Scenario,
  UseCase,
} from "./types";
import type { FaultResponse } from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<PathAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace, or a failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "energise";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "rectifier-trips"];

export async function fetchPowerPath(
  scenario: string = DEFAULT_SCENARIO,
): Promise<PowerPathResponse> {
  const query =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/powerpath") + query);
  if (!r.ok) throw new Error(`powerpath ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// A reader's own scenario through the same ledger (the labs). Same endpoint
// as the trace, by POST; the GET above is unchanged.
export async function runPowerPath(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/powerpath"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`powerpath ${r.status}`);
  return r.json();
}

// The power swing on the DC bus (DCI-043): one load shape through the three
// storage layers. The default preset sends no parameter.
export const DEFAULT_SWING_PRESET = "training-step";

export async function fetchSwing(
  preset: string = DEFAULT_SWING_PRESET,
): Promise<import("./types").SwingResponse> {
  const query =
    preset === DEFAULT_SWING_PRESET ? "" : `&preset=${encodeURIComponent(preset)}`;
  const r = await apiFetch(url("/swing") + query);
  if (!r.ok) throw new Error(`swing ${r.status}`);
  return r.json();
}

// A short on the DC bus (TI-044). Only the level and the loop inductance go to
// the backend: every device and hold-up choice is already in the answer.
export async function fetchFault(inductanceUh: number): Promise<FaultResponse> {
  const r = await apiFetch(`${url("/fault")}&inductanceUh=${inductanceUh}`);
  if (!r.ok) throw new Error(`fault ${r.status}`);
  return r.json();
}

// The breaker's race (DCI-258). One answer carries every capacitance,
// inductance and delay the section offers, so only the level is sent.
export async function fetchFaultRace(): Promise<import("./types").BreakerRaceResponse> {
  const r = await apiFetch(url("/faultrace"));
  if (!r.ok) throw new Error(`faultrace ${r.status}`);
  return r.json();
}

import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  BringUpResponse,
  CatalogCategory,
  PowerCapInputs,
  PowerCapResponse,
  ScenarioId,
  ScenarioInfo,
  SubsystemMap,
  TelemetryResponse,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<SubsystemMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The bring-up request is unchanged; a failure scenario adds ?scenario=.
export async function fetchBringUp(
  scenario: ScenarioId = "bring-up",
): Promise<BringUpResponse> {
  const q = scenario === "bring-up" ? "" : `&scenario=${scenario}`;
  const r = await apiFetch(url("/bringup") + q);
  if (!r.ok) throw new Error(`bringup ${r.status}`);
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

// A POST, so that the hosted site can run the pure model in the browser for
// inputs no snapshot holds. The level travels in the body for the same reason.
export async function fetchPowerCap(
  inputs: PowerCapInputs,
): Promise<PowerCapResponse> {
  const r = await apiFetch(`${BASE}/powercap`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...inputs, level: getLevel() }),
  });
  if (!r.ok) throw new Error(`powercap ${r.status}`);
  return r.json();
}

// The defaults, once per reading level. The panel moves its sliders with
// src/telemetry.ts, so no request carries an interval or a fleet size.
export async function fetchTelemetry(): Promise<TelemetryResponse> {
  const r = await apiFetch(url("/telemetry"));
  if (!r.ok) throw new Error(`telemetry ${r.status}`);
  return r.json();
}

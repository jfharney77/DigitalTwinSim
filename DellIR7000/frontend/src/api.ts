import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  LeakOrder,
  LoadStepResponse,
  RackAnatomy,
  Scenario,
  ThermalResponse,
  TransientResponse,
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

export async function fetchAnatomy(): Promise<RackAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The healthy trace is requested without ?scenario=, as before scenarios.
export async function fetchThermal(
  scenario = "healthy",
  order: LeakOrder = "power-first",
): Promise<ThermalResponse> {
  const q =
    scenario === "healthy"
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}&order=${order}`;
  const r = await apiFetch(url("/thermal") + q);
  if (!r.ok) throw new Error(`thermal ${r.status}`);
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

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchLoadStep(): Promise<LoadStepResponse> {
  const r = await apiFetch(url("/loadstep"));
  if (!r.ok) throw new Error(`loadstep ${r.status}`);
  return r.json();
}

// One run. The numbers do not depend on the reading level, so no ?level=.
// The delay is one of the stops GET /api/loadstep lists, sent as it is
// written there ("0.1", "1"), which is also how the hosted build names files.
export async function fetchTransient(
  strategy: string,
  delayS: number,
  caseId: string,
): Promise<TransientResponse> {
  const r = await apiFetch(
    `${BASE}/transient?strategy=${strategy}&telemetryDelay=${String(delayS)}&case=${caseId}`,
  );
  if (!r.ok) throw new Error(`transient ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  ScenarioInfo,
  CatalogCategory,
  ClickResponse,
  LedgerResponse,
  PipelineAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { ledgerQuery } from "./ledgerQuery";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<PipelineAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace, or a failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "gpu-bound";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "cpu-bound", "jitter", "refresh-ceiling"];

export async function fetchClick(
  scenario: string = DEFAULT_SCENARIO,
): Promise<ClickResponse> {
  const query =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/click") + query);
  if (!r.ok) throw new Error(`click ${r.status}`);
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

// The click's ledger with a monitor's scanout and a mouse's report rate in
// place of the trace's two constants. The defaults send no parameter.
export async function fetchLedger(
  monitor: string,
  mouseRateHz: number,
): Promise<LedgerResponse> {
  const r = await apiFetch(url("/ledger") + ledgerQuery(monitor, mouseRateHz));
  if (!r.ok) throw new Error(`ledger ${r.status}`);
  return r.json();
}

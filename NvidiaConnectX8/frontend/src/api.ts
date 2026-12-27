import { getLevel } from "./level";
import type {
  CacheInputs,
  CachePlan,
  PathInputs,
  PathPlan,
  ScenarioInfo,
  CatalogCategory,
  TransferResponse,
  PathAnatomy,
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

export async function fetchAnatomy(): Promise<PathAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace, or a failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "transfer";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "registration-fails"];

export async function fetchTransfer(
  scenario: string = DEFAULT_SCENARIO,
): Promise<TransferResponse> {
  const query =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/transfer") + query);
  if (!r.ok) throw new Error(`transfer ${r.status}`);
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

// The registration cache. The default inputs are a plain GET (snapshotted on
// the hosted site); anything else is POSTed to the same engine.
export const DEFAULT_CACHE: CacheInputs = {
  buffers: 192,
  alpha: 0.8,
  cache: 64,
  messageGb: 1,
  pipelined: false,
};

export async function fetchRegcache(inputs: CacheInputs): Promise<CachePlan> {
  const isDefault = (Object.keys(DEFAULT_CACHE) as (keyof CacheInputs)[]).every(
    (k) => inputs[k] === DEFAULT_CACHE[k],
  );
  const r = isDefault
    ? await apiFetch(url("/regcache"))
    : await apiFetch(url("/regcache"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      });
  if (!r.ok) throw new Error(`regcache ${r.status}`);
  return r.json();
}

// The PCIe path. As with the cache: the default is a plain GET, anything else
// is POSTed to the same engine.
export const DEFAULT_PATH: PathInputs = {
  adapterA: "gen6",
  gpuA: "gen5",
  adapterB: "gen6",
  gpuB: "gen5",
  payloadBytes: 0,
};

export async function fetchPath(inputs: PathInputs): Promise<PathPlan> {
  const isDefault = (Object.keys(DEFAULT_PATH) as (keyof PathInputs)[]).every(
    (k) => inputs[k] === DEFAULT_PATH[k],
  );
  const r = isDefault
    ? await apiFetch(url("/path"))
    : await apiFetch(url("/path"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      });
  if (!r.ok) throw new Error(`path ${r.status}`);
  return r.json();
}

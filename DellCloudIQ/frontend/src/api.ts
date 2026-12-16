import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  AlarmRequest,
  AlarmResponse,
  CapacityResponse,
  CapacitySeriesId,
  CatalogCategory,
  PipelineResponse,
  PlatformMap,
  ScenarioInfo,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<PlatformMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export const HEALTHY = "healthy";

// The healthy trace is the endpoint's default, so it is requested exactly as
// before; a failure scenario adds ?scenario=<id>.
export async function fetchPipeline(
  scenario: string = HEALTHY,
): Promise<PipelineResponse> {
  const extra =
    scenario === HEALTHY ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/pipeline") + extra);
  if (!r.ok) throw new Error(`pipeline ${r.status}`);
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

// The capacity forecast (DCI-183). The default lead time and risk are a GET,
// so the hosted build has them ready; other values go to the engine.
export const DEFAULT_LEAD_DAYS = 45;
export const DEFAULT_ALPHA = 0.05;

export async function fetchCapacity(
  series: CapacitySeriesId,
  leadDays: number,
  alpha: number,
): Promise<CapacityResponse> {
  const r =
    leadDays === DEFAULT_LEAD_DAYS && alpha === DEFAULT_ALPHA
      ? await apiFetch(url("/capacity") + `&series=${series}`)
      : await apiFetch(url("/capacity/forecast"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ series, leadDays, alpha }),
        });
  if (!r.ok) throw new Error(`capacity ${r.status}`);
  return r.json();
}

// The false-alarm page (TI-049). The default fleet and rule are a GET, so the
// hosted build has them ready; other values go to the engine.
export const DEFAULT_ALARMS: AlarmRequest = {
  systems: 500,
  metrics: 10,
  sigma: 3,
  persist: 3,
  rho: 0,
  cycle: 0,
  shift: 2,
  spike: 5,
};

export async function fetchAlarms(request: AlarmRequest): Promise<AlarmResponse> {
  const isDefault = (Object.keys(DEFAULT_ALARMS) as (keyof AlarmRequest)[]).every(
    (k) => request[k] === DEFAULT_ALARMS[k],
  );
  const r = isDefault
    ? await apiFetch(url("/alarms"))
    : await apiFetch(url("/alarms/check"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
      });
  if (!r.ok) throw new Error(`alarms ${r.status}`);
  return r.json();
}

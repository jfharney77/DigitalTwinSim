import { getLevel } from "./level";
import type {
  CacheMode,
  FleetResponse,
  ScenarioInfo,
  StartupResponse,
  CatalogCategory,
  StackAnatomy,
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

export async function fetchAnatomy(): Promise<StackAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace this twin plays by default, and the id the backend lists it under.
export const DEFAULT_SCENARIO = "startup";

export const PROBE_SCENARIO = "probe-too-short";
// What GET serves for that scenario; anything else is posted to /api/probe.
export const PROBE_DEFAULTS: ProbeSettings = {
  failureThreshold: 30,
  cache: "container",
};
export interface ProbeSettings {
  failureThreshold: number;
  cache: CacheMode;
}

// The trace, or the failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export async function fetchStartup(
  scenario: string = DEFAULT_SCENARIO,
  probe: ProbeSettings = PROBE_DEFAULTS,
): Promise<StartupResponse> {
  if (
    scenario === PROBE_SCENARIO &&
    (probe.failureThreshold !== PROBE_DEFAULTS.failureThreshold ||
      probe.cache !== PROBE_DEFAULTS.cache)
  ) {
    const posted = await apiFetch("/api/probe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...probe, level: getLevel() }),
    });
    if (!posted.ok) throw new Error(`probe ${posted.status}`);
    return posted.json();
  }
  const extra =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/startup") + extra);
  if (!r.ok) throw new Error(`startup ${r.status}`);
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

// Many hosts at once (DCI-264). The default link sends no parameter. The answer
// carries every fleet size the slider offers.
export async function fetchFleet(hostLinkGbps: number | null): Promise<FleetResponse> {
  const extra = hostLinkGbps === null ? "" : `&hostLinkGbps=${hostLinkGbps}`;
  const r = await apiFetch(url("/fleet") + extra);
  if (!r.ok) throw new Error(`fleet ${r.status}`);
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

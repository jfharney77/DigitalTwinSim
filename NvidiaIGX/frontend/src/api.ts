import { getLevel } from "./level";
import type {
  ScenarioInfo,
  CatalogCategory,
  FrameResponse,
  HeartbeatInputs,
  HeartbeatResponse,
  MachinesResponse,
  BoardAnatomy,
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

export async function fetchAnatomy(): Promise<BoardAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The trace this twin plays by default, and the id the backend lists it under.
export const DEFAULT_SCENARIO = "frame";

// The trace, or the failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export async function fetchFrame(
  scenario: string = DEFAULT_SCENARIO,
): Promise<FrameResponse> {
  const extra =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/frame") + extra);
  if (!r.ok) throw new Error(`frame ${r.status}`);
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

// The heartbeat window priced both ways (DCI-149). Defaults send no extra
// parameter, so the default request is the snapshotted one.
const HEARTBEAT_DEFAULTS: HeartbeatInputs = {
  windowMode: "fixed",
  model: "independent",
  periodMs: 10,
  beats: 3,
  q: 0.001,
  pauseRatePerS: 1,
  pauseMeanMs: 2,
  targetPerYear: 1,
  histogram: "",
  histogramHours: 1,
  stoppingMs: 200,
};
const HEARTBEAT_PARAM: Record<keyof HeartbeatInputs, string> = {
  windowMode: "window_mode",
  model: "model",
  periodMs: "period_ms",
  beats: "beats",
  q: "q",
  pauseRatePerS: "pause_rate_per_s",
  pauseMeanMs: "pause_mean_ms",
  targetPerYear: "target_per_year",
  histogram: "histogram",
  histogramHours: "histogram_hours",
  stoppingMs: "stopping_ms",
};

export { HEARTBEAT_DEFAULTS };

export async function fetchHeartbeat(inputs: HeartbeatInputs): Promise<HeartbeatResponse> {
  let extra = "";
  for (const k of Object.keys(HEARTBEAT_PARAM) as (keyof HeartbeatInputs)[]) {
    if (inputs[k] !== HEARTBEAT_DEFAULTS[k]) {
      extra += `&${HEARTBEAT_PARAM[k]}=${encodeURIComponent(String(inputs[k]))}`;
    }
  }
  const r = await apiFetch(url("/heartbeat") + extra);
  if (!r.ok) throw new Error(`heartbeat ${r.status}`);
  return r.json();
}

export async function fetchMachines(): Promise<MachinesResponse> {
  const r = await apiFetch(url("/machines"));
  if (!r.ok) throw new Error(`machines ${r.status}`);
  return r.json();
}

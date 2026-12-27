import { getLevel } from "./level";
import type {
  BlurModel,
  LcFitModel,
  LcResponseModel,
  LcSettleModel,
  LcSettleTransition,
  OverdriveModel,
  CatalogCategory,
  FramesResponse,
  RunResponse,
  Scenario,
  ScenarioInfo,
  ChainAnatomy,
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

export async function fetchAnatomy(): Promise<ChainAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The frame trace, or the failure scenario served from the same endpoint.
// The default scenario sends no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "frames";

export async function fetchFrames(
  scenario: string = DEFAULT_SCENARIO,
): Promise<FramesResponse> {
  const q =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/frames") + q);
  if (!r.ok) throw new Error(`frames ${r.status}`);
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

// A reader's own scenario through the same three presentations (the labs).
// Same endpoint as the trace, by POST; the GET above is unchanged.
export async function runFrames(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/frames"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`frames ${r.status}`);
  return r.json();
}

export async function fetchBlur(): Promise<BlurModel> {
  const r = await apiFetch(url("/blur"));
  if (!r.ok) throw new Error(`blur ${r.status}`);
  return r.json();
}

// The overdrive strip (TI-028). Default values are left out of the query, so
// the hosted build finds its snapshot (frontend/static.json).
export async function fetchOverdrive(
  scenario: string,
  tauMs: number,
  full: boolean,
): Promise<OverdriveModel> {
  let q = url("/overdrive");
  if (scenario !== DEFAULT_SCENARIO) q += `&scenario=${encodeURIComponent(scenario)}`;
  if (tauMs !== 3) q += `&tau_ms=${tauMs}`;
  if (full) q += "&transition=full";
  const r = await apiFetch(q);
  if (!r.ok) throw new Error(`overdrive ${r.status}`);
  return r.json();
}

// The director-model strip (DCI-313).
export async function fetchLcResponse(): Promise<LcResponseModel> {
  const r = await apiFetch(url("/lcresponse"));
  if (!r.ok) throw new Error(`lcresponse ${r.status}`);
  return r.json();
}

// The per-frame settle strip (DCI-313). Defaults are left out of the query so
// the hosted build finds its snapshot.
export async function fetchLcSettle(
  scenario: string,
  transition: LcSettleTransition,
): Promise<LcSettleModel> {
  let q = url("/lcsettle");
  if (scenario !== DEFAULT_SCENARIO) q += `&scenario=${encodeURIComponent(scenario)}`;
  if (transition !== "0-63") q += `&step=${transition}`;
  const r = await apiFetch(q);
  if (!r.ok) throw new Error(`lcsettle ${r.status}`);
  return r.json();
}

// The director model against a measured matrix (DCI-313).
export async function fetchLcFit(): Promise<LcFitModel> {
  const r = await apiFetch(url("/lcfit"));
  if (!r.ok) throw new Error(`lcfit ${r.status}`);
  return r.json();
}

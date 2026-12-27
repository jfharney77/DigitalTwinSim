import { getLevel } from "./level";
import type {
  Counterfactual,
  ScenarioInfo,
  CatalogCategory,
  FrontierResponse,
  GenerateResponse,
  PrefillAttempt,
  PrefillOutcome,
  PrefillResponse,
  ShapesResponse,
  BatchResponse,
  PipelineAnatomy,
  RunResponse,
  Scenario,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Explain } from "./types";
import type { Lab, LabResult } from "./labs";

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

// The trace this twin plays by default, and the id the backend lists it under.
export const DEFAULT_SCENARIO = "dynamic-batching";

// The trace, or the failure scenario served from the same endpoint. The
// default scenario sends no parameter, so that request is unchanged.
export async function fetchBatch(
  scenario: string = DEFAULT_SCENARIO,
): Promise<BatchResponse> {
  const extra =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/batch") + extra);
  if (!r.ok) throw new Error(`batch ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

// The batch-delay sweep: every number on the #frontier page.
export async function fetchFrontier(): Promise<FrontierResponse> {
  const r = await apiFetch(url("/frontier"));
  if (!r.ok) throw new Error(`frontier ${r.status}`);
  return r.json();
}

// A reader's own scenario through the same scheduler (the labs). Same
// endpoint as the trace, by POST; the GET above is unchanged.
export async function runBatch(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/batch"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`batch ${r.status}`);
  return r.json();
}

// Inputs of different shapes: the panel under the comparison rows (TI-076).
export async function fetchShapes(): Promise<ShapesResponse> {
  const r = await apiFetch(url("/shapes"));
  if (!r.ok) throw new Error(`shapes ${r.status}`);
  return r.json();
}

// In-flight batching for a model that generates (DCI-119): every run on the
// #generate page in one answer.
export async function fetchGenerate(): Promise<GenerateResponse> {
  const r = await apiFetch(url("/generate"));
  if (!r.ok) throw new Error(`generate ${r.status}`);
  return r.json();
}

// Prefill beside in-flight decode (DCI-303): the panel under the KV table on
// #generate. Estimates from a roofline model, with the simulation that
// checks them.
export async function fetchPrefill(): Promise<PrefillResponse> {
  const r = await apiFetch(url("/prefill"));
  if (!r.ok) throw new Error(`prefill ${r.status}`);
  return r.json();
}

// The prefill lab and the utilisation control (DCI-303): one configuration
// priced on the same roofline, and the lab that grades it. Its own routes,
// so /api/labs and /api/explain are the batching labs' alone.
export async function postPrefillAttempt(a: PrefillAttempt): Promise<PrefillOutcome> {
  const r = await apiFetch(`${BASE}/prefill/attempt`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(a),
  });
  if (!r.ok) throw new Error(`prefill attempt ${r.status}`);
  return r.json();
}

export async function fetchPrefillLabs(): Promise<Lab<PrefillAttempt>[]> {
  const r = await apiFetch(url("/prefill/labs"));
  if (!r.ok) throw new Error(`prefill labs ${r.status}`);
  return r.json();
}

export async function fetchPrefillExplain(): Promise<Explain[]> {
  const r = await apiFetch(url("/prefill/explain"));
  if (!r.ok) throw new Error(`prefill explain ${r.status}`);
  return r.json();
}

export async function gradePrefillLab(id: string, a: PrefillAttempt): Promise<LabResult> {
  const r = await apiFetch(`${BASE}/prefill/labs/${encodeURIComponent(id)}/grade?level=${getLevel()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(a),
  });
  if (!r.ok) throw new Error(`prefill grade ${r.status}`);
  return r.json();
}

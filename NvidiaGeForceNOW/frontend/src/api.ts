import { getLevel } from "./level";
import type {
  Counterfactual,
  Scenario,
  CatalogCategory,
  DataCapResponse,
  JitterResponse,
  RateControlResponse,
  StreamResponse,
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

// The happy path is requested with no scenario parameter, so its URL is what
// it was before scenarios existed.
export async function fetchStream(scenario = "healthy"): Promise<StreamResponse> {
  const q = scenario === "healthy" ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/stream") + q);
  if (!r.ok) throw new Error(`stream ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

// The jitter buffer sized from the path (DCI-140). /api/stream is unchanged;
// path=none here is the same trace with three zeroed fields added.
export async function fetchJitter(path: string): Promise<JitterResponse> {
  const r = await apiFetch(url("/jitter") + `&path=${encodeURIComponent(path)}`);
  if (!r.ok) throw new Error(`jitter ${r.status}`);
  return r.json();
}

// The default inputs only: the panel recomputes from the answer's rates.
export async function fetchDataCap(): Promise<DataCapResponse> {
  const r = await apiFetch(url("/datacap"));
  if (!r.ok) throw new Error(`datacap ${r.status}`);
  return r.json();
}

// The rate controller (DCI-308). One answer for the default settings; the
// panel reruns the frame loop for the reader's (ratecontrol.ts).
export async function fetchRateControl(): Promise<RateControlResponse> {
  const r = await apiFetch(url("/ratecontrol"));
  if (!r.ok) throw new Error(`ratecontrol ${r.status}`);
  return r.json();
}

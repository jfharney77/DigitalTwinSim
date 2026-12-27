import { getLevel } from "./level";
import type {
  Counterfactual,
  CatalogCategory,
  DiagnosisResponse,
  SwitchAnatomy,
  LightpathResponse,
  ResiliencyResponse,
  RingLockResponse,
  Scenario,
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

export async function fetchAnatomy(): Promise<SwitchAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The happy path is requested with no scenario parameter, so its URL is what
// it was before scenarios existed.
// `cause` is the one-port-dark scenario's; the default cause sends none.
export async function fetchLightpath(
  scenario = "healthy",
  cause = "",
): Promise<LightpathResponse> {
  const q =
    (scenario === "healthy" ? "" : `&scenario=${encodeURIComponent(scenario)}`) +
    (cause ? `&cause=${encodeURIComponent(cause)}` : "");
  const r = await apiFetch(url("/lightpath") + q);
  if (!r.ok) throw new Error(`lightpath ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchDiagnosis(): Promise<DiagnosisResponse> {
  const r = await apiFetch(url("/diagnosis"));
  if (!r.ok) throw new Error(`diagnosis ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

export async function fetchResiliency(): Promise<ResiliencyResponse> {
  const r = await apiFetch(url("/resiliency"));
  if (!r.ok) throw new Error(`resiliency ${r.status}`);
  return r.json();
}

export async function fetchRingLock(): Promise<RingLockResponse> {
  const r = await apiFetch(url("/ring-lock"));
  if (!r.ok) throw new Error(`ring-lock ${r.status}`);
  return r.json();
}

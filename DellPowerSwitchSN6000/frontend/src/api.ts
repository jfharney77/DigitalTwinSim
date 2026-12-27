import { apiFetch } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  CatalogCategory,
  FabricAnatomy,
  FabricResponse,
  LinkForecastResponse,
  LinkLoadsResponse,
  Scenario,
  SprayResponse,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<FabricAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The healthy trace is the endpoint's default, so it is requested exactly as
// it was before scenarios existed.
export async function fetchFabric(
  scenario = "healthy",
  watchdog = true,
): Promise<FabricResponse> {
  let q = scenario === "healthy" ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  // Only the pause storm has a watchdog to turn off.
  if (scenario === "pause-storm" && !watchdog) q += "&watchdog=off";
  const r = await apiFetch(url("/fabric") + q);
  if (!r.ok) throw new Error(`fabric ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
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

// Per-link loads for the healthy trace (DCI-291): beside the trace, not in it.
export async function fetchLinkLoads(): Promise<LinkLoadsResponse> {
  const r = await apiFetch(url("/linkloads"));
  if (!r.ok) throw new Error(`linkloads ${r.status}`);
  return r.json();
}

// The reorder model (DCI-293). Only the scenario is sent: every NIC choice
// the panel offers is already a case in the answer, so a hosted copy with no
// backend can serve it from a snapshot.
export async function fetchSpray(scenario = "healthy"): Promise<SprayResponse> {
  const q = scenario === "healthy" ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/spray") + q);
  if (!r.ok) throw new Error(`spray ${r.status}`);
  return r.json();
}

// The gray link's margin over the 20 days before its trace (DCI-033). Beside
// the trace, not in it; only the level is sent, so a snapshot can answer.
export async function fetchLinkForecast(): Promise<LinkForecastResponse> {
  const r = await apiFetch(url("/linkforecast"));
  if (!r.ok) throw new Error(`linkforecast ${r.status}`);
  return r.json();
}

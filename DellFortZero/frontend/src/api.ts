import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  AccessResponse,
  CatalogCategory,
  OutageResponse,
  ScenarioInfo,
  TtlInputs,
  TtlResponse,
  UseCase,
  ZeroTrustMap,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ZeroTrustMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchAccess(): Promise<AccessResponse> {
  const r = await apiFetch(url("/access"));
  if (!r.ok) throw new Error(`access ${r.status}`);
  return r.json();
}

// The engine-down scenario and its two endings. The default trace above is
// requested without either parameter.
export async function fetchOutage(
  scenario: string,
  bypass: boolean,
): Promise<OutageResponse> {
  const ending = bypass ? "&bypass=true" : "";
  const r = await apiFetch(
    `${url("/access")}&scenario=${encodeURIComponent(scenario)}${ending}`,
  );
  if (!r.ok) throw new Error(`access ${r.status}`);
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

// The grant-lifetime planner carries no leveled prose, so no ?level=. With no
// body it is the default; with one, the reader's own figures (run in the
// browser by the real ttl.py on the hosted site).
export async function fetchTtl(inputs?: TtlInputs): Promise<TtlResponse> {
  const r = await apiFetch(
    `${BASE}/ttl`,
    inputs
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(inputs),
        }
      : undefined,
  );
  if (!r.ok) throw new Error(`ttl ${r.status}`);
  return r.json();
}

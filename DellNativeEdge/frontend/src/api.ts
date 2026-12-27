import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  Availability,
  AvailabilityRequest,
  CatalogCategory,
  OnboardResponse,
  ScenarioInfo,
  PlatformMap,
  UseCase,
  WanProvision,
  WanRequest,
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

// The happy path is the endpoint's default; a failure scenario is the same
// endpoint with ?scenario=<id>.
export const HAPPY_SCENARIO = "zero-touch";

export async function fetchOnboard(
  scenario: string = HAPPY_SCENARIO,
): Promise<OnboardResponse> {
  const q =
    scenario === HAPPY_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/onboard") + q);
  if (!r.ok) throw new Error(`onboard ${r.status}`);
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

// Site and fleet availability. A POST, so the hosted build answers any slider
// position with the same code; the default body is prebaked (static.json).
export async function fetchAvailability(
  req: AvailabilityRequest,
): Promise<Availability> {
  const r = await apiFetch(`${BASE}/availability`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`availability ${r.status}`);
  return r.json();
}

// Provisioning over a slow or failing WAN. A POST for the same reason.
export async function fetchWan(req: WanRequest): Promise<WanProvision> {
  const r = await apiFetch(`${BASE}/wan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`wan ${r.status}`);
  return r.json();
}

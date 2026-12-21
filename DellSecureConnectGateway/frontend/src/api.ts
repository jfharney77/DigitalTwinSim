import { getLevel } from "./level";
import type {
  ApprovalVariant,
  CatalogCategory,
  CoverageResponse,
  HeldLineResponse,
  RestartChoice,
  ScenarioInfo,
  StormResponse,
  SupportResponse,
  GatewayMap,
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

export async function fetchAnatomy(): Promise<GatewayMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchSupport(
  variant: ApprovalVariant | null = null,
  restart: RestartChoice | null = null,
): Promise<SupportResponse> {
  let query = "";
  if (restart) {
    query = `&scenario=${RESTART_SCENARIO}&transport=${restart.transport}&outage=${restart.outage}`;
  } else if (variant) {
    query = `&coverage=${variant.coverage}`;
    // The default request time is left out: static hosting snapshots the
    // others (frontend/static.json) and the omitted case.
    if (variant.requestAt !== "tue-1000") query += `&requestAt=${variant.requestAt}`;
    if (variant.timeout !== null) query += `&timeout=${variant.timeout}`;
  }
  const r = await apiFetch(url("/support") + query);
  if (!r.ok) throw new Error(`support ${r.status}`);
  return r.json();
}

export const RESTART_SCENARIO = "drive-fails-during-gateway-restart";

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

export async function fetchCoverage(): Promise<CoverageResponse> {
  const r = await apiFetch(`${BASE}/coverage`);
  if (!r.ok) throw new Error(`coverage ${r.status}`);
  return r.json();
}

export async function fetchStorm(): Promise<StormResponse> {
  const r = await apiFetch(url("/storm"));
  if (!r.ok) throw new Error(`storm ${r.status}`);
  return r.json();
}

// DCI-349: the whole table in one answer; the choice is made in the browser.
export async function fetchHeldLine(): Promise<HeldLineResponse> {
  const r = await apiFetch(url("/heldline"));
  if (!r.ok) throw new Error(`heldline ${r.status}`);
  return r.json();
}

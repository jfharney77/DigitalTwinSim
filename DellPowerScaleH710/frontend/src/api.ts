import { getLevel } from "./level";
import type {
  CatalogCategory,
  ClusterAnatomy,
  DriveHealthResponse,
  NamespaceResponse,
  PolicyBet,
  ScenarioInfo,
  UseCase,
  VibrationResponse,
  BacktestResponse,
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

export async function fetchAnatomy(): Promise<ClusterAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// No scenario means the default trace; a scenario id is one GET /api/scenarios
// lists.
export async function fetchNamespace(
  scenario: string | null = null,
): Promise<NamespaceResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(url("/namespace") + extra);
  if (!r.ok) throw new Error(`namespace ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// Numbers only, so it takes no reading level (DCI-235).
export async function fetchPolicy(young: number, cold: number): Promise<PolicyBet> {
  const r = await apiFetch(`${BASE}/policy?young=${young}&cold=${cold}`);
  if (!r.ok) throw new Error(`policy ${r.status}`);
  return r.json();
}

// Numbers only, like the policy bet (DCI-323).
export async function fetchVibration(drive: string, forcing: number): Promise<VibrationResponse> {
  const r = await apiFetch(`${BASE}/vibration?drive=${drive}&forcing=${forcing}`);
  if (!r.ok) throw new Error(`vibration ${r.status}`);
  return r.json();
}

// Numbers and short labels only (DCI-268).
export async function fetchDriveHealth(afr: string): Promise<DriveHealthResponse> {
  const r = await apiFetch(`${BASE}/drive-health?afr=${afr}`);
  if (!r.ok) throw new Error(`drive-health ${r.status}`);
  return r.json();
}

// DCI-268's backtest on one quarter of Backblaze's data; numbers and short labels.
export async function fetchDriveBacktest(): Promise<BacktestResponse> {
  const r = await apiFetch(`${BASE}/drive-health/backtest`);
  if (!r.ok) throw new Error(`drive-health/backtest ${r.status}`);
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

import { getLevel } from "./level";
import type {
  CatalogCategory,
  DropsResponse,
  LatencyResponse,
  Mount,
  ScenarioId,
  ScenarioInfo,
  ThermalResponse,
  SessionResponse,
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

export async function fetchSession(scenario: ScenarioId): Promise<SessionResponse> {
  // The recorded session is asked for without the parameter, as before.
  const extra = scenario === "session" ? "" : `&scenario=${scenario}`;
  const r = await apiFetch(url("/session") + extra);
  if (!r.ok) throw new Error(`session ${r.status}`);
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

export async function fetchDrops(): Promise<DropsResponse> {
  const r = await apiFetch(url("/drops"));
  if (!r.ok) throw new Error(`drops ${r.status}`);
  return r.json();
}

export async function fetchThermal(room: number, mount: Mount): Promise<ThermalResponse> {
  const r = await apiFetch(`${BASE}/thermal?level=${getLevel()}&room=${room}&mount=${mount}`);
  if (!r.ok) throw new Error(`thermal ${r.status}`);
  return r.json();
}

export async function fetchLatency(): Promise<LatencyResponse> {
  const r = await apiFetch(url("/latency"));
  if (!r.ok) throw new Error(`latency ${r.status}`);
  return r.json();
}

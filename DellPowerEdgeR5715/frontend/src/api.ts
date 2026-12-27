import { getLevel } from "./level";
import type { BackupResponse, BuildRow, CatalogCategory, ScenarioInfo, ServerAnatomy, UseCase } from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The story trace is a GET, so the hosted static build answers it from a
// snapshot. The default story sends no scenario, so its request never changes.
export const STORY_SCENARIO = "backup-night";

export async function fetchBackup(scenario: string): Promise<BackupResponse> {
  const q = scenario === STORY_SCENARIO ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(`${url("/backup")}${q}`);
  if (!r.ok) throw new Error(`backup ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// Every build the controls can reach, in one GET with no parameters: the
// static build answers it from one snapshot, and the page looks a build up.
export async function fetchBuilds(): Promise<BuildRow[]> {
  const r = await apiFetch(`${BASE}/builds`);
  if (!r.ok) throw new Error(`builds ${r.status}`);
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

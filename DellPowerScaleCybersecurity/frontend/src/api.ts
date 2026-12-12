import { getLevel } from "./level";
import type {
  CatalogCategory,
  PlatformAnatomy,
  IncidentResponse,
  UseCase,
  DetectorId,
  OwnerProfile,
  SlowReport,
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

export async function fetchAnatomy(): Promise<PlatformAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchIncident(): Promise<IncidentResponse> {
  const r = await apiFetch(url("/incident"));
  if (!r.ok) throw new Error(`incident ${r.status}`);
  return r.json();
}

export async function fetchSlowIncident(
  detector: DetectorId,
): Promise<IncidentResponse> {
  const r = await apiFetch(
    `${BASE}/incident?attacker=slow&detector=${detector}&level=${getLevel()}`,
  );
  if (!r.ok) throw new Error(`slow incident ${r.status}`);
  return r.json();
}

export async function postSlow(profile: OwnerProfile): Promise<SlowReport> {
  const r = await apiFetch(url("/slow"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile }),
  });
  if (r.status === 422) throw new Error("A figure is outside the range its box allows.");
  if (!r.ok) throw new Error(`slow ${r.status}`);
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

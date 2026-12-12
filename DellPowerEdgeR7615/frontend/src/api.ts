import { getLevel } from "./level";
import type {
  CatalogCategory,
  AssembleResponse,
  BuildRequest,
  BuildVerdict,
  Options,
  ServerAnatomy,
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

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The story trace is a GET, so the hosted static build answers it from a
// snapshot. A reader's own build is a POST: the static build answers that
// with the engine itself (docs/STATIC_HOSTING.md).
export async function fetchAssemble(): Promise<AssembleResponse> {
  const r = await apiFetch(url("/assemble"));
  if (!r.ok) throw new Error(`assemble ${r.status}`);
  return r.json();
}

export async function fetchVerdict(build: BuildRequest): Promise<BuildVerdict> {
  const r = await apiFetch(`${BASE}/verdict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(build),
  });
  if (!r.ok) throw new Error(`verdict ${r.status}`);
  return r.json();
}

export async function fetchOptions(): Promise<Options> {
  const r = await apiFetch(`${BASE}/options`);
  if (!r.ok) throw new Error(`options ${r.status}`);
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

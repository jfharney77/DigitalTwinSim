import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  LeverRequest,
  Levers,
  LifecycleMap,
  MaterialLedger,
  MaterialResponse,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<LifecycleMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchLifecycle(): Promise<MaterialResponse> {
  const r = await apiFetch(url("/lifecycle"));
  if (!r.ok) throw new Error(`lifecycle ${r.status}`);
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

export async function fetchMaterials(): Promise<MaterialLedger> {
  const r = await apiFetch(url("/materials"));
  if (!r.ok) throw new Error(`materials ${r.status}`);
  return r.json();
}

export async function fetchTour(): Promise<TourResponse> {
  const r = await apiFetch(url("/tour"));
  if (!r.ok) throw new Error(`tour ${r.status}`);
  return r.json();
}

// The lever ranking. A POST, so the hosted build answers any slider position
// with the same code under Pyodide; the default body is prebaked (static.json).
export async function fetchLevers(req: LeverRequest): Promise<Levers> {
  const r = await apiFetch(`${BASE}/levers`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!r.ok) throw new Error(`levers ${r.status}`);
  return r.json();
}

import { getDockModel } from "./dock";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  DockResponse,
  DockAnatomy,
  DriveBudget,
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

// The default dock is asked for without ?model=, so its URLs are unchanged.
function dockUrl(path: string): string {
  const model = getDockModel();
  return model === "sd25tb5" ? url(path) : `${url(path)}&model=${model}`;
}

export async function fetchAnatomy(): Promise<DockAnatomy> {
  const r = await apiFetch(dockUrl("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchDock(): Promise<DockResponse> {
  const r = await apiFetch(dockUrl("/dock"));
  if (!r.ok) throw new Error(`dock ${r.status}`);
  return r.json();
}

export async function fetchDriveBudget(): Promise<DriveBudget> {
  const r = await apiFetch(url("/drive-budget"));
  if (!r.ok) throw new Error(`drive-budget ${r.status}`);
  return r.json();
}

export async function fetchCatalog(): Promise<CatalogCategory[]> {
  const r = await apiFetch(dockUrl("/catalog"));
  if (!r.ok) throw new Error(`catalog ${r.status}`);
  return r.json();
}

export async function fetchUseCases(): Promise<UseCase[]> {
  const r = await apiFetch(url("/usecases"));
  if (!r.ok) throw new Error(`usecases ${r.status}`);
  return r.json();
}

// The tour is the Thunderbolt dock's, whatever the picker says.
export async function fetchTourStage(): Promise<[DockAnatomy, DockResponse]> {
  const [an, dock] = await Promise.all([apiFetch(url("/anatomy")), apiFetch(url("/dock"))]);
  if (!an.ok || !dock.ok) throw new Error(`tour stage ${an.status} ${dock.status}`);
  return [await an.json(), await dock.json()];
}

export async function fetchTour(): Promise<TourResponse> {
  const r = await apiFetch(url("/tour"));
  if (!r.ok) throw new Error(`tour ${r.status}`);
  return r.json();
}

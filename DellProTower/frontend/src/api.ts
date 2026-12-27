import { getLevel } from "./level";
import { DEFAULT_ORDER } from "./order";
import type {
  BuildResponse,
  CatalogCategory,
  Order,
  TowerAnatomy,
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

// The default order's parts are left off the URL, so the default request is
// the bare route.
function orderQuery(order: Order): string {
  return (["cpu", "card", "supply"] as const)
    .filter((k) => order[k] !== DEFAULT_ORDER[k])
    .map((k) => `&${k}=${order[k]}`)
    .join("");
}

export async function fetchAnatomy(): Promise<TowerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchBuild(order: Order = DEFAULT_ORDER): Promise<BuildResponse> {
  const r = await apiFetch(`${url("/build")}${orderQuery(order)}`);
  if (!r.ok) throw new Error(`build ${r.status}`);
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

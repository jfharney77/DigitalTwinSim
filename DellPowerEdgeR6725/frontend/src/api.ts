import { getLevel } from "./level";
import type {
  CatalogCategory,
  CoolingResponse,
  NearestResponse,
  Options,
  OrderRequest,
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

// The default order is a GET, so the hosted static build answers it from a
// snapshot. Any other order is a POST with the order in the body: the static
// build answers that with the engine itself (docs/STATIC_HOSTING.md), where a
// GET query it never enumerated would be a 404.
export async function fetchCooling(order: OrderRequest | null): Promise<CoolingResponse> {
  const r = order
    ? await apiFetch(url("/cooling"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(order),
      })
    : await apiFetch(url("/cooling"));
  if (!r.ok) throw new Error(`cooling ${r.status}`);
  return r.json();
}

// The nearest air orders for one order. Same GET/POST split as fetchCooling,
// for the same reason.
export async function fetchNearest(order: OrderRequest | null): Promise<NearestResponse> {
  const r = order
    ? await apiFetch(url("/nearest"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...order, keep: ["class"] }),
      })
    : await apiFetch(url("/nearest"));
  if (!r.ok) throw new Error(`nearest ${r.status}`);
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

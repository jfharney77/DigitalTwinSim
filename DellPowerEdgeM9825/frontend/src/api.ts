import { getLevel } from "./level";
import type {
  CatalogCategory,
  MarginResponse,
  MarginsPage,
  PackingPage,
  PackingResponse,
  PowerOnResponse,
  RackAnatomy,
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

export async function fetchAnatomy(): Promise<RackAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchPowerOn(): Promise<PowerOnResponse> {
  const r = await apiFetch(url("/poweron"));
  if (!r.ok) throw new Error(`poweron ${r.status}`);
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

export async function fetchMargins(): Promise<MarginsPage> {
  const r = await apiFetch(url("/margins"));
  if (!r.ok) throw new Error(`margins ${r.status}`);
  return r.json();
}

// The sliders: numbers only, so no reading level.
export async function fetchMarginsAt(body: {
  socketWatts: number;
  flowLpm: number;
  shelvesOn: number;
}): Promise<MarginResponse> {
  const r = await apiFetch(`${BASE}/margins`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`margins ${r.status}`);
  return r.json();
}

export async function fetchPacking(): Promise<PackingPage> {
  const r = await apiFetch(url("/packing"));
  if (!r.ok) throw new Error(`packing ${r.status}`);
  return r.json();
}

// The slider: numbers only, so no reading level.
export async function fetchPackingAt(busy: number): Promise<PackingResponse> {
  const r = await apiFetch(`${BASE}/packing`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ busy }),
  });
  if (!r.ok) throw new Error(`packing ${r.status}`);
  return r.json();
}

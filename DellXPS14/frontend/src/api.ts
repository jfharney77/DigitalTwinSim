import { getLevel } from "./level";
import type {
  CatalogCategory,
  DayResponse,
  ClaimsResponse,
  LaptopAnatomy,
  MachineId,
  MachineInfo,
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

export async function fetchAnatomy(): Promise<LaptopAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The XPS 14 is the default and its URL carries no machine parameter. The
// hot-bag night adds one, and its deep-idle share only when it is not the
// stated 50%.
export async function fetchDay(
  machine: MachineId = "xps14",
  hotBag = false,
  deepShare = 50,
): Promise<DayResponse> {
  let q = machine === "xps14" ? "" : `&machine=${machine}`;
  if (hotBag) q += "&scenario=hot-bag";
  if (hotBag && deepShare !== 50) q += `&deep_idle_share_pct=${deepShare}`;
  const r = await apiFetch(url("/day") + q);
  if (!r.ok) throw new Error(`day ${r.status}`);
  return r.json();
}

export async function fetchMachines(): Promise<MachineInfo[]> {
  const r = await apiFetch(`${BASE}/machines`);
  if (!r.ok) throw new Error(`machines ${r.status}`);
  return r.json();
}

export async function fetchClaims(): Promise<ClaimsResponse> {
  const r = await apiFetch(url("/claims"));
  if (!r.ok) throw new Error(`claims ${r.status}`);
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

import { getLevel } from "./level";
import type {
  CatalogCategory,
  DeskResponse,
  DeskAnatomy,
  MonitorId,
  MonitorInfo,
  UseCase,
  ViewingResponse,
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

// The 52-inch monitor is the default and its URL carries no monitor parameter.
function monitorUrl(path: string, monitor: MonitorId): string {
  return monitor === "u5226kw" ? url(path) : `${url(path)}&monitor=${monitor}`;
}

export async function fetchMonitors(): Promise<MonitorInfo[]> {
  const r = await apiFetch(`${BASE}/monitors`);
  if (!r.ok) throw new Error(`monitors ${r.status}`);
  return r.json();
}

export async function fetchAnatomy(monitor: MonitorId = "u5226kw"): Promise<DeskAnatomy> {
  const r = await apiFetch(monitorUrl("/anatomy", monitor));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchDesk(monitor: MonitorId = "u5226kw"): Promise<DeskResponse> {
  const r = await apiFetch(monitorUrl("/desk", monitor));
  if (!r.ok) throw new Error(`desk ${r.status}`);
  return r.json();
}

// One request carries every slider stop, so moving the seat needs no server.
export async function fetchViewing(monitor: MonitorId = "u5226kw"): Promise<ViewingResponse> {
  const r = await apiFetch(monitorUrl("/viewing", monitor));
  if (!r.ok) throw new Error(`viewing ${r.status}`);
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

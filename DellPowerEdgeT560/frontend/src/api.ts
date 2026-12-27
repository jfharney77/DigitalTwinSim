import { getLevel } from "./level";
import type {
  CatalogCategory,
  DayResponse,
  EveningResponse,
  HeatResponse,
  ListenerResponse,
  RoomId,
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

export async function fetchAnatomy(): Promise<TowerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchOffice(): Promise<DayResponse> {
  const r = await apiFetch(url("/office"));
  if (!r.ok) throw new Error(`office ${r.status}`);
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

// DCI-120. The three values come from fixed lists (src/roomPlan.ts) that
// frontend/static.json repeats, so every request the page can make has a
// snapshot on the hosted build. No level: this answer carries no leveled prose.
export async function fetchListener(
  distance: string,
  room: RoomId,
  towers: number,
): Promise<ListenerResponse> {
  const r = await apiFetch(
    `${BASE}/listener?distance_m=${distance}&room=${room}&towers=${towers}`,
  );
  if (!r.ok) throw new Error(`listener ${r.status}`);
  return r.json();
}

// TI-119. ua comes from the slider's fixed list (src/heatPlot.ts), which
// frontend/static.json repeats.
export async function fetchRoomHeat(ua: number): Promise<HeatResponse> {
  const r = await apiFetch(`${url("/room")}&ua=${ua}`);
  if (!r.ok) throw new Error(`room ${r.status}`);
  return r.json();
}

// DCI-379. The same fixed ua list as the card above; watts and c stay at the
// backend's defaults, so every request has a snapshot on the hosted build.
export async function fetchEvening(ua: number): Promise<EveningResponse> {
  const r = await apiFetch(`${url("/evening")}&ua=${ua}`);
  if (!r.ok) throw new Error(`evening ${r.status}`);
  return r.json();
}

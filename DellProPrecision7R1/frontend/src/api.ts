import { getLevel } from "./level";
import type {
  CatalogCategory,
  RackFitResponse,
  SeatsResponse,
  SessionResponse,
  StackAnatomy,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse, TurboData } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<StackAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchSession(): Promise<SessionResponse> {
  const r = await apiFetch(url("/session"));
  if (!r.ok) throw new Error(`session ${r.status}`);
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

// The processor's first minutes (DCI-173) and seats per link (DCI-225). Both
// are separate from the session trace.
export async function fetchTurbo(inlet: string): Promise<TurboData> {
  const r = await apiFetch(`${url("/turbo")}&inlet=${inlet}`);
  if (!r.ok) throw new Error(`turbo ${r.status}`);
  return r.json();
}

export async function fetchSeats(): Promise<SeatsResponse> {
  const r = await apiFetch(url("/seats"));
  if (!r.ok) throw new Error(`seats ${r.status}`);
  return r.json();
}

// How many of these one rack carries (TI-021). One answer holds every choice
// the page offers.
export async function fetchRackFit(): Promise<RackFitResponse> {
  const r = await apiFetch(url("/rackfit"));
  if (!r.ok) throw new Error(`rackfit ${r.status}`);
  return r.json();
}

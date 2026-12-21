import { getLevel } from "./level";
import type {
  BiometricsResponse,
  CatalogCategory,
  RetireResponse,
  SignInResponse,
  SafeIdAnatomy,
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

export async function fetchAnatomy(): Promise<SafeIdAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchSignIn(): Promise<SignInResponse> {
  const r = await apiFetch(url("/signin"));
  if (!r.ok) throw new Error(`signin ${r.status}`);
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

// The actions go in the planner's own order, which the static build's
// snapshots are named by (frontend/static.json).
export async function fetchRetire(actions: string[]): Promise<RetireResponse> {
  const q = actions.length ? `&actions=${actions.join(",")}` : "";
  const r = await apiFetch(`${url("/retire")}${q}`);
  if (!r.ok) throw new Error(`retire ${r.status}`);
  return r.json();
}

export async function fetchBiometrics(): Promise<BiometricsResponse> {
  const r = await apiFetch(url("/biometrics"));
  if (!r.ok) throw new Error(`biometrics ${r.status}`);
  return r.json();
}

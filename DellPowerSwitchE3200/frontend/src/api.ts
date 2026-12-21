import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  BootResponse,
  CatalogCategory,
  ChassisAnatomy,
  Explain,
  Lab,
  LabResult,
  PoePage,
  PoeReport,
  PoeRequest,
  UseCase,
  WifiPage,
  WifiReport,
  WifiRequest,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ChassisAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchBoot(scenario?: string | null): Promise<BootResponse> {
  const extra = scenario ? `&scenario=${scenario}` : "";
  const r = await apiFetch(url("/boot") + extra);
  if (!r.ok) throw new Error(`boot ${r.status}`);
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

async function get<T>(path: string): Promise<T> {
  const r = await apiFetch(url(path));
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

async function post<T>(path: string, body: PoeRequest | WifiRequest): Promise<T> {
  const r = await apiFetch(url(path), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

export const fetchPoe = () => get<PoePage>("/poe");
export const fetchExplain = () => get<Explain[]>("/explain");
export const fetchLabs = () => get<Lab[]>("/labs");
export const planPoe = (body: PoeRequest) => post<PoeReport>("/poe/plan", body);
export const gradeLab = (id: string, body: PoeRequest) =>
  post<LabResult>(`/labs/${id}/grade`, body);
export const fetchWifi = () => get<WifiPage>("/wifi-edge");
export const planWifi = (body: WifiRequest) => post<WifiReport>("/wifi-edge/plan", body);

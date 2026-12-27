import { getLevel } from "./level";
import type {
  CatalogCategory,
  ChassisAnatomy,
  MetroStudy,
  PowerOnResponse,
  ScenarioInfo,
  SpsStudy,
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

export async function fetchAnatomy(): Promise<ChassisAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// A battery is sent only with the battery-aging scenario; without one this is
// the request it always was.
export async function fetchPowerOn(
  battery?: { ageYears: number; cabinetC: number },
): Promise<PowerOnResponse> {
  const extra = battery
    ? `&scenario=battery-aging&ageYears=${battery.ageYears}&cabinetC=${battery.cabinetC}`
    : "";
  const r = await apiFetch(url("/poweron") + extra);
  if (!r.ok) throw new Error(`poweron ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchSps(): Promise<SpsStudy> {
  const r = await apiFetch(url("/sps"));
  if (!r.ok) throw new Error(`sps ${r.status}`);
  return r.json();
}

export async function fetchMetro(
  failure: string,
  arbiter: string,
): Promise<MetroStudy> {
  const r = await apiFetch(`${url("/metro")}&failure=${failure}&arbiter=${arbiter}`);
  if (!r.ok) throw new Error(`metro ${r.status}`);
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

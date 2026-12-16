import { getLevel } from "./level";
import type {
  CatalogCategory,
  PowerOnResponse,
  BoxAnatomy,
  ColdStartChoice,
  ColdStartResponse,
  PumpStopPhase,
  PumpStopResponse,
  UseCase,
  WeatherChoice,
  WeatherResponse,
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

export async function fetchAnatomy(): Promise<BoxAnatomy> {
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

// The weather replay is numbers only, so it takes no reading level.
export async function fetchWeather(c: WeatherChoice): Promise<WeatherResponse> {
  const r = await apiFetch(
    `${BASE}/weather?paint=${c.paint}&orientation=${c.orientation}&wind=${c.wind}`,
  );
  if (!r.ok) throw new Error(`weather ${r.status}`);
  return r.json();
}

export async function fetchColdStart(c: ColdStartChoice): Promise<ColdStartResponse> {
  const r = await apiFetch(
    `${url("/coldstart")}&leak=${c.leak}&ambient=${c.ambient}&heater=${c.heater}`,
  );
  if (!r.ok) throw new Error(`coldstart ${r.status}`);
  return r.json();
}

export async function fetchPumpStop(phase: PumpStopPhase): Promise<PumpStopResponse> {
  const r = await apiFetch(`${url("/pumpstop")}&phase=${phase}`);
  if (!r.ok) throw new Error(`pumpstop ${r.status}`);
  return r.json();
}

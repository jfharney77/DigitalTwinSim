import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  BuildInfo,
  CatalogCategory,
  ChassisAnatomy,
  ExchangeResponse,
  LimitsResponse,
  PowerOnResponse,
  UseCase,
} from "./types";

const BASE = "/api";

// Requests for prose carry the reader's level; the backend resolves it and
// returns plain strings. `params` are added beside it.
async function get<T>(path: string, params: Record<string, string | number> = {}, leveled = true): Promise<T> {
  const query = new URLSearchParams();
  if (leveled) query.set("level", String(getLevel()));
  for (const [k, v] of Object.entries(params)) query.set(k, String(v));
  const r = await apiFetch(`${BASE}${path}?${query}`);
  if (!r.ok) throw new Error(`${path.slice(1)} ${r.status}`);
  return r.json();
}

export const fetchAnatomy = (build: string) => get<ChassisAnatomy>("/anatomy", { build });
export const fetchPowerOn = (build: string) => get<PowerOnResponse>("/poweron", { build });
export const fetchExchange = (build: string) => get<ExchangeResponse>("/exchange", { build });
export const fetchBuilds = () => get<BuildInfo[]>("/builds", {}, false);
export const fetchLimits = (altitudeM: number, cpuTdpW: number, dimm: string) =>
  get<LimitsResponse>("/limits", { altitudeM, cpuTdpW, dimm }, false);
export const fetchCatalog = () => get<CatalogCategory[]>("/catalog");
export const fetchUseCases = () => get<UseCase[]>("/usecases");
export const fetchTour = () => get<TourResponse>("/tour");

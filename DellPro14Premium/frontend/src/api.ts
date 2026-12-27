import { getLevel } from "./level";
import type {
  CatalogCategory,
  FleetRequest,
  FleetResponse,
  ModelsResponse,
  LaptopAnatomy,
  RepairResponse,
  ScenarioInfo,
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

// `config` is a Pro 14 Plus card id; null is the Pro 14 Premium's trace.
export async function fetchRepair(
  config: string | null = null,
  scenario: string | null = null,
): Promise<RepairResponse> {
  const build = config
    ? `&model=pb14250&config=${encodeURIComponent(config)}`
    : scenario
      ? `&scenario=${encodeURIComponent(scenario)}`
      : "";
  const r = await apiFetch(`${url("/repair")}${build}`);
  if (!r.ok) throw new Error(`repair ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchModels(): Promise<ModelsResponse> {
  const r = await apiFetch(url("/models"));
  if (!r.ok) throw new Error(`models ${r.status}`);
  return r.json();
}

export async function fetchFleet(): Promise<FleetResponse> {
  const r = await apiFetch(url("/fleet"));
  if (!r.ok) throw new Error(`fleet ${r.status}`);
  return r.json();
}

export async function postFleet(body: FleetRequest): Promise<FleetResponse> {
  const r = await apiFetch(url("/fleet"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`fleet ${r.status}`);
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

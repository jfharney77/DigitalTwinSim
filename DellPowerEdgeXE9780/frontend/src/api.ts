import { getLevel } from "./level";
import type {
  CatalogCategory,
  NicFaultAnswer,
  NicFaultRequest,
  NicFaultTable,
  PowerOnResponse,
  NodeAnatomy,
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

export async function fetchAnatomy(): Promise<NodeAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchPowerOn(scenario: string | null = null): Promise<PowerOnResponse> {
  const extra = scenario ? `&scenario=${encodeURIComponent(scenario)}` : "";
  const r = await apiFetch(url("/poweron") + extra);
  if (!r.ok) throw new Error(`poweron ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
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

// One dead SuperNIC (DCI-344). The table is a plain GET; the reader's
// settings go as a POST, so the static build answers them with the real
// module under Pyodide.
export async function fetchNicFaultTable(): Promise<NicFaultTable> {
  const r = await apiFetch(`${BASE}/nic-fault`);
  if (!r.ok) throw new Error(`nic-fault ${r.status}`);
  return r.json();
}

export async function fetchNicFault(body: NicFaultRequest): Promise<NicFaultAnswer> {
  const r = await apiFetch(`${BASE}/nic-fault`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`nic-fault ${r.status}`);
  return r.json();
}

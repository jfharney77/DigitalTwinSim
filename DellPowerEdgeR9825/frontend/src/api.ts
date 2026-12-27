import { getLevel } from "./level";
import type {
  CatalogCategory,
  ConsolidateResponse,
  FaultResponse,
  FallbackResponse,
  HoldInputs,
  NodeAnatomy,
  Scenario,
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

export async function fetchConsolidate(): Promise<ConsolidateResponse> {
  const r = await apiFetch(url("/consolidate"));
  if (!r.ok) throw new Error(`consolidate ${r.status}`);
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

// No inputs: the illustrative defaults (a snapshot on the hosted site). With
// inputs: the reader's own figures, computed by the same pure module.
export async function fetchFallback(inputs?: Partial<HoldInputs>): Promise<FallbackResponse> {
  const r = await apiFetch(
    url("/fallback"),
    inputs && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(inputs),
    },
  );
  if (!r.ok) throw new Error(`fallback ${r.status}`);
  return r.json();
}

// A fault after the consolidation. 256 GB is the default and is not sent.
export async function fetchFault(scenario: string, dimm: string): Promise<FaultResponse> {
  const size = dimm === "128" ? "&dimm=128" : "";
  const r = await apiFetch(`${url("/consolidate")}&scenario=${encodeURIComponent(scenario)}${size}`);
  if (!r.ok) throw new Error(`consolidate ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

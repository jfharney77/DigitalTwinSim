import { getLevel } from "./level";
import type {
  Counterfactual,
  CatalogCategory,
  CompactionResponse,
  ExchangeResponse,
  JoinsResponse,
  LakehouseAnatomy,
  QueryResponse,
  RewriteResponse,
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

export async function fetchAnatomy(): Promise<LakehouseAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchQuery(): Promise<QueryResponse> {
  const r = await apiFetch(url("/query"));
  if (!r.ok) throw new Error(`query ${r.status}`);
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

export async function fetchCounterfactual(): Promise<Counterfactual> {
  const r = await apiFetch(url("/counterfactual"));
  if (!r.ok) throw new Error(`counterfactual ${r.status}`);
  return r.json();
}

export async function fetchCompaction(
  query: { files_per_h?: number; hot_share?: number; compaction_cost_s?: number; interval_h?: number },
): Promise<CompactionResponse> {
  const extra = Object.entries(query)
    .map(([k, v]) => `&${k}=${v}`)
    .join("");
  const r = await apiFetch(url("/compaction") + extra);
  if (!r.ok) throw new Error(`compaction ${r.status}`);
  return r.json();
}

export async function fetchExchange(
  query: { customers?: string; returns?: string; limit_gb?: number },
): Promise<ExchangeResponse> {
  const extra = Object.entries(query)
    .map(([k, v]) => `&${k}=${v}`)
    .join("");
  const r = await apiFetch(url("/exchange") + extra);
  if (!r.ok) throw new Error(`exchange ${r.status}`);
  return r.json();
}

// DCI-398. No parameters are sent: the answer carries every switch setting the
// page offers (its presets), so a hosted copy with no backend shows them all.
export async function fetchJoins(): Promise<JoinsResponse> {
  const r = await apiFetch(url("/joins"));
  if (!r.ok) throw new Error(`joins ${r.status}`);
  return r.json();
}

// DCI-304. No parameters: the page switches between this answer and /query, so
// a hosted copy with no backend shows both.
export async function fetchRewrite(): Promise<RewriteResponse> {
  const r = await apiFetch(url("/rewrite"));
  if (!r.ok) throw new Error(`rewrite ${r.status}`);
  return r.json();
}

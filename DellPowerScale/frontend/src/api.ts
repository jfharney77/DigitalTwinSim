import { getLevel } from "./level";
import type {
  CatalogCategory,
  ClusterAnatomy,
  DurabilityQuery,
  DurabilityResponse,
  NamespaceResponse,
  OverheadResponse,
  ProtectionQuery,
  ProtectionResponse,
  Scenario,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import { HAPPY_SCENARIO } from "./overhead";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ClusterAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchNamespace(
  scenario: string = HAPPY_SCENARIO,
): Promise<NamespaceResponse> {
  // The default trace is asked for exactly as before scenarios existed.
  const q = scenario === HAPPY_SCENARIO ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(`${url("/namespace")}${q}`);
  if (!r.ok) throw new Error(`namespace ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<Scenario[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// What protection costs (DCI-394): one GET, snapshotted at every level.
export async function fetchOverhead(): Promise<OverheadResponse> {
  const r = await apiFetch(url("/overhead"));
  if (!r.ok) throw new Error(`overhead ${r.status}`);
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

// The protection explorer. The default pool is a GET (snapshotted at every
// level on the hosted site); any other pool is a POST, which the hosted site
// answers by running the backend's pure protection module under Pyodide.
export async function fetchProtection(
  query: ProtectionQuery | null,
): Promise<ProtectionResponse> {
  const r = query
    ? await apiFetch(url("/protection"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(query),
      })
    : await apiFetch(url("/protection"));
  if (!r.ok) throw new Error(`protection ${r.status}`);
  return r.json();
}

// The file-size view (TI-134). The default file on the default pool is a GET,
// so the hosted site has it at every reading level; anything else is a POST.
export async function fetchFileSize(
  body: ProtectionQuery | null,
  defaultKib: number,
): Promise<ProtectionResponse> {
  if (body) return fetchProtection(body);
  const r = await apiFetch(`${url("/protection")}&file_kib=${defaultKib}`);
  if (!r.ok) throw new Error(`protection ${r.status}`);
  return r.json();
}

// Mirroring, neighborhoods and outages that end (DCI-008). The default pool is
// a GET (snapshotted at every level); any other is a POST, which the hosted
// site answers by running the backend's pure module under Pyodide.
export async function fetchDurability(
  query: DurabilityQuery | null,
): Promise<DurabilityResponse> {
  const r = query
    ? await apiFetch(url("/durability"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(query),
      })
    : await apiFetch(url("/durability"));
  if (!r.ok) throw new Error(`durability ${r.status}`);
  return r.json();
}

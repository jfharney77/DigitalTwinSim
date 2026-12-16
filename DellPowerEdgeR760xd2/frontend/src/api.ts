import { getLevel } from "./level";
import type {
  CatalogCategory,
  AirflowResponse,
  BuildRequest,
  Options,
  ServerAnatomy,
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

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The default build is a GET, so the hosted static build answers it from a
// snapshot. Any other build is a POST with the build in the body: the static
// build answers that with the engine itself (docs/STATIC_HOSTING.md).
// fail adds ?fail=1: one of the six fans stops after the fans settle.
export async function fetchAirflow(build: BuildRequest | null, fail = false): Promise<AirflowResponse> {
  const path = url("/airflow") + (fail ? "&fail=1" : "");
  const r = build
    ? await apiFetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(build),
      })
    : await apiFetch(path);
  if (!r.ok) throw new Error(`airflow ${r.status}`);
  return r.json();
}

export async function fetchOptions(): Promise<Options> {
  const r = await apiFetch(`${BASE}/options`);
  if (!r.ok) throw new Error(`options ${r.status}`);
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

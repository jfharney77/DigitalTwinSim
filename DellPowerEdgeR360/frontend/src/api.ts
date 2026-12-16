import { getLevel } from "./level";
import type { BuildRequest, CatalogCategory, LeversResponse, Options, ServerAnatomy, TraceResponse, UseCase } from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { TWIN } from "./twin";

const BASE = "/api";

// Every request carries the reader's current level; the backend resolves the
// prose and returns plain strings (backend/app/leveling.py).
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<ServerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The default build is a GET, so the hosted static build answers it from a
// snapshot. Any other build is a POST, which the static build answers with
// the engine itself (docs/STATIC_HOSTING.md).
export async function fetchTrace(build: BuildRequest | null): Promise<TraceResponse> {
  const r = build
    ? await apiFetch(url(TWIN.trace), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(build),
      })
    : await apiFetch(url(TWIN.trace));
  if (!r.ok) throw new Error(`trace ${r.status}`);
  return r.json();
}

// As with the trace: the untouched panel is a GET the static build has a
// snapshot of, anything else is a POST the engine answers. `ua` null means the
// walls alone, the server's default.
export async function fetchLevers(
  build: BuildRequest | null,
  itWatts: number,
  ua: number | null,
): Promise<LeversResponse> {
  const untouched = !build && itWatts === 500 && ua === null;
  const r = untouched
    ? await apiFetch(url("/levers"))
    : await apiFetch(url("/levers"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...build, itWatts, ...(ua === null ? {} : { ua }) }),
      });
  if (!r.ok) throw new Error(`levers ${r.status}`);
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

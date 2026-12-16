import { getLevel } from "./level";
import type {
  CatalogCategory,
  ShiftResponse,
  BuildShiftResponse,
  ColdShiftResponse,
  LaptopAnatomy,
  PoolInputs,
  PoolResponse,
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

export async function fetchShift(): Promise<ShiftResponse> {
  const r = await apiFetch(url("/shift"));
  if (!r.ok) throw new Error(`shift ${r.status}`);
  return r.json();
}

export async function fetchBuildShift(model: string, secondBay: string): Promise<BuildShiftResponse> {
  const r = await apiFetch(`${url("/shift")}&model=${model}&second_bay=${secondBay}`);
  if (!r.ok) throw new Error(`shift ${r.status}`);
  return r.json();
}

export async function fetchColdShift(spare: string, model: string): Promise<ColdShiftResponse> {
  const r = await apiFetch(`${url("/coldshift")}&spare=${spare}&model=${model}`);
  if (!r.ok) throw new Error(`coldshift ${r.status}`);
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

/** The spare pool. The default crew is a plain GET (the hosted site holds a
 *  snapshot of it); any other crew is a POST of the same inputs. */
export async function fetchPool(inputs: PoolInputs, isDefault: boolean): Promise<PoolResponse> {
  const r = isDefault
    ? await apiFetch(url("/pool"))
    : await apiFetch(url("/pool"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      });
  if (!r.ok) throw new Error(`pool ${r.status}`);
  return r.json();
}

import { getLevel } from "./level";
import type {
  BufferResponse,
  CatalogCategory,
  FabricAnatomy,
  FabricResponse,
  UseCase,
} from "./types";
import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string, extra = ""): string {
  return `${BASE}${path}?level=${getLevel()}${extra}`;
}

export async function fetchAnatomy(): Promise<FabricAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// linkPorts: QSFP28 ports per switch on the VLT pair link (1 or 2). The
// default trace is 1, and only a non-default value goes on the URL.
export async function fetchFabric(linkPorts = 1): Promise<FabricResponse> {
  const r = await apiFetch(url("/pair", linkPorts === 1 ? "" : `&link_ports=${linkPorts}`));
  if (!r.ok) throw new Error(`pair ${r.status}`);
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

// Every mix of senders comes back at once; only the burst length is asked for.
export async function fetchBuffer(burstMs: number): Promise<BufferResponse> {
  const r = await apiFetch(url("/buffer", `&burst_ms=${burstMs}`));
  if (!r.ok) throw new Error(`buffer ${r.status}`);
  return r.json();
}

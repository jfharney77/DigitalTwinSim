import { getLevel } from "./level";
import type {
  CatalogCategory,
  ChunkingResponse,
  LoopResponse,
  ScenarioInfo,
  SharingResponse,
  RobotAnatomy,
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

export async function fetchAnatomy(): Promise<RobotAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The control-cycle trace, or the failure scenario served from the same
// endpoint. The default scenario sends no parameter, so that request is
// unchanged.
export const DEFAULT_SCENARIO = "loop";

export async function fetchLoop(
  scenario: string = DEFAULT_SCENARIO,
): Promise<LoopResponse> {
  const q =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/loop") + q);
  if (!r.ok) throw new Error(`loop ${r.status}`);
  return r.json();
}

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchChunking(): Promise<ChunkingResponse> {
  const r = await apiFetch(url("/chunking"));
  if (!r.ok) throw new Error(`chunking ${r.status}`);
  return r.json();
}

export async function fetchSharing(): Promise<SharingResponse> {
  const r = await apiFetch(url("/sharing"));
  if (!r.ok) throw new Error(`sharing ${r.status}`);
  return r.json();
}

// The same answer with the reader's own kernel length.
export async function fetchSharingAt(
  kernelMs: number,
): Promise<SharingResponse> {
  const r = await apiFetch(`${url("/sharing")}&kernelMs=${kernelMs}`);
  if (!r.ok) throw new Error(`sharing ${r.status}`);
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

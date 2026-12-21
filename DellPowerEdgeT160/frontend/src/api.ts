import { getLevel } from "./level";
import { DEFAULT_CUT } from "./types";
import type {
  CatalogCategory,
  CutChoice,
  CutResponse,
  LossCurveResponse,
  OddsResponse,
  ScenarioInfo,
  OfficeResponse,
  TowerAnatomy,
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

export async function fetchAnatomy(): Promise<TowerAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export async function fetchOffice(): Promise<OfficeResponse> {
  const r = await apiFetch(url("/office"));
  if (!r.ok) throw new Error(`office ${r.status}`);
  return r.json();
}

// Only the choices that differ from the backend's defaults are sent, which is
// also the set the static build prebakes (frontend/static.json).
export async function fetchCut(choice: CutChoice): Promise<CutResponse> {
  let extra = "&scenario=power-cut";
  if (choice.cut !== DEFAULT_CUT.cut) extra += `&cut=${choice.cut}`;
  if (choice.ups !== DEFAULT_CUT.ups) extra += `&ups=${choice.ups}`;
  if (choice.restart !== DEFAULT_CUT.restart) extra += `&restart=${choice.restart}`;
  const r = await apiFetch(url("/office") + extra);
  if (!r.ok) throw new Error(`power cut ${r.status}`);
  return r.json();
}

// DCI-369: the loss curve fitted below 20% load, beside the held figure.
export async function fetchLossCurve(): Promise<LossCurveResponse> {
  const r = await apiFetch(url("/losscurve"));
  if (!r.ok) throw new Error(`loss curve ${r.status}`);
  return r.json();
}

// DCI-368: the odds behind the scripted year.
export async function fetchOdds(): Promise<OddsResponse> {
  const r = await apiFetch(url("/odds"));
  if (!r.ok) throw new Error(`odds ${r.status}`);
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

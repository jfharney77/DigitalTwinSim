import { getLevel } from "./level";
import type {
  CatalogCategory,
  ChallengeAnswer,
  EvidenceResponse,
  VerifyResponse,
  ScenarioInfo,
  WindowAnswer,
  TrustMap,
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

export async function fetchAnatomy(): Promise<TrustMap> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

export const BASELINE = "baseline";

// The default trace is requested without ?scenario=, exactly as before.
export async function fetchVerify(
  scenario: string = BASELINE,
): Promise<VerifyResponse> {
  const q =
    scenario === BASELINE ? "" : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/verify") + q);
  if (!r.ok) throw new Error(`verify ${r.status}`);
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

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

// The blind-window panel (DCI-155). A POST, so the static build answers it
// with the real engine under Pyodide.
export async function fetchWindow(body: {
  intervalH: number;
  bootsPerDay: number;
  offlineShare: number;
}): Promise<WindowAnswer> {
  const r = await apiFetch(`${BASE}/window`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`window ${r.status}`);
  return r.json();
}

// The design comparison (TI-089).
export async function fetchChallenge(): Promise<ChallengeAnswer> {
  const r = await apiFetch(url("/challenge"));
  if (!r.ok) throw new Error(`challenge ${r.status}`);
  return r.json();
}

// The bytes and digests the map draws (DCI-336). No prose, so no level.
export async function fetchEvidence(
  scenario: string = BASELINE,
): Promise<EvidenceResponse> {
  const q =
    scenario === BASELINE ? "" : `?scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(`${BASE}/evidence${q}`);
  if (!r.ok) throw new Error(`evidence ${r.status}`);
  return r.json();
}

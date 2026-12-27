import { apiFetch } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  CatalogCategory,
  EncryptedKnobs,
  ScenarioInfo,
  TraceResponse,
  SiteAnatomy,
  WindowKnobs,
  UseCase,
} from "./types";

const BASE = "/api";

// Every request carries the reader's current level. The backend
// resolves the prose server-side and returns plain strings, so the
// wire types are unchanged — see backend/app/leveling.py.
function url(path: string): string {
  return `${BASE}${path}?level=${getLevel()}`;
}

export async function fetchAnatomy(): Promise<SiteAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The default scenario is requested without the parameter, so the happy
// path's request is exactly what it always was.
export const DEFAULT_SCENARIO = "attack-recovery";

export const ENCRYPTED_SCENARIO = "encrypted-nightly";

export const DEFAULT_KNOBS: EncryptedKnobs = {
  encryptedShare: 0.25,
  usableTb: 100,
  nights: 3,
  reEncrypt: false,
};

// The replication-window scenarios (DCI-395). Their defaults are the plain
// GET; another link or overrun policy is posted to the engine.
export const WINDOW_SCENARIOS = ["ten-gig-vault", "big-change"];

export const DEFAULT_WINDOW_KNOBS: WindowKnobs = { linkGbps: 10, onOverrun: "extend" };

export async function fetchLifecycle(
  scenario: string = DEFAULT_SCENARIO,
  knobs: EncryptedKnobs = DEFAULT_KNOBS,
  windowKnobs: WindowKnobs = DEFAULT_WINDOW_KNOBS,
): Promise<TraceResponse> {
  if (
    WINDOW_SCENARIOS.includes(scenario) &&
    (windowKnobs.linkGbps !== DEFAULT_WINDOW_KNOBS.linkGbps ||
      windowKnobs.onOverrun !== DEFAULT_WINDOW_KNOBS.onOverrun)
  ) {
    const p = await apiFetch(url("/lifecycle/window"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ preset: scenario, ...windowKnobs }),
    });
    if (!p.ok) throw new Error(`lifecycle ${p.status}`);
    return p.json();
  }
  // The default knobs are the plain GET (a static snapshot can answer it);
  // any other choice is posted to the engine.
  const changed = (Object.keys(DEFAULT_KNOBS) as (keyof EncryptedKnobs)[]).some(
    (k) => knobs[k] !== DEFAULT_KNOBS[k],
  );
  if (scenario === ENCRYPTED_SCENARIO && changed) {
    const p = await apiFetch(url("/lifecycle/encrypted"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(knobs),
    });
    if (!p.ok) throw new Error(`lifecycle ${p.status}`);
    return p.json();
  }
  const q =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/lifecycle") + q);
  if (!r.ok) throw new Error(`lifecycle ${r.status}`);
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

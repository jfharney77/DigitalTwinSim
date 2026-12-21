import { getLevel } from "./level";
import type {
  CadenceInputs,
  CadencePlan,
  Counterfactual,
  CatalogCategory,
  IndexAnatomy,
  IndexResponse,
  ScenarioInfo,
  SizingInputs,
  SizingPlan,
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

export async function fetchAnatomy(): Promise<IndexAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The main trace, or an index-lost scenario from the same endpoint.
export const DEFAULT_SCENARIO = "index-built";

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchIndex(
  scenario: string = DEFAULT_SCENARIO,
): Promise<IndexResponse> {
  const r = await apiFetch(
    scenario === DEFAULT_SCENARIO
      ? url("/index")
      : `${url("/index")}&scenario=${encodeURIComponent(scenario)}`,
  );
  if (!r.ok) throw new Error(`index ${r.status}`);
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

// No inputs: the plan at its defaults (a plain GET, which the hosted site
// answers from a snapshot). With inputs: a POST, answered by the same
// sizing.py in the backend or, on the hosted site, in the browser.
export async function fetchSizing(inputs?: SizingInputs): Promise<SizingPlan> {
  const r = inputs
    ? await apiFetch(url("/sizing"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      })
    : await apiFetch(url("/sizing"));
  if (!r.ok) throw new Error(`sizing ${r.status}`);
  return r.json();
}

// The export-cadence planner (DCI-328), on the same pattern: defaults by GET,
// a moved slider by POST, answered by cadence.py in either place.
export async function fetchCadence(inputs?: CadenceInputs): Promise<CadencePlan> {
  const r = inputs
    ? await apiFetch(url("/cadence"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      })
    : await apiFetch(url("/cadence"));
  if (!r.ok) throw new Error(`cadence ${r.status}`);
  return r.json();
}

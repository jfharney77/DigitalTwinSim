import { getLevel } from "./level";
import type {
  CatalogCategory,
  CheckpointResponse,
  PoolAnatomy,
  RunResponse,
  Scenario,
  ScheduleResponse,
  ScenarioInfo,
  PowerResponse,
  ThrashInput,
  ThrashResponse,
  TopologyResponse,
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

export async function fetchAnatomy(): Promise<PoolAnatomy> {
  const r = await apiFetch(url("/anatomy"));
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// The traces this twin can play. The first is the happy path; it is requested
// with no parameter, so that request is unchanged.
export const DEFAULT_SCENARIO = "one-day";
export const SCENARIO_IDS = [DEFAULT_SCENARIO, "non-preemptible-over-quota"];

export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  const r = await apiFetch(url("/scenarios"));
  if (!r.ok) throw new Error(`scenarios ${r.status}`);
  return r.json();
}

export async function fetchSchedule(
  scenario: string = DEFAULT_SCENARIO,
): Promise<ScheduleResponse> {
  const which =
    scenario === DEFAULT_SCENARIO
      ? ""
      : `&scenario=${encodeURIComponent(scenario)}`;
  const r = await apiFetch(url("/schedule") + which);
  if (!r.ok) throw new Error(`schedule ${r.status}`);
  return r.json();
}

// The same day with each training workload's checkpoint interval set from
// how often it is interrupted (DCI-104). The slider's positions are the mean
// minutes a borrower runs before a reclaim; frontend/static.json lists the
// same values so the hosted build has every one, and a backend test keeps
// the three lists equal.
export const BORROW_MEAN_CHOICES = [30, 60, 120, 250, 480, 960];
export const DEFAULT_BORROW_MEAN = 250;

export async function fetchCheckpointing(
  borrowMean: number = DEFAULT_BORROW_MEAN,
): Promise<CheckpointResponse> {
  const r = await apiFetch(url("/checkpointing") + `&borrow_mean=${borrowMean}`);
  if (!r.ok) throw new Error(`checkpointing ${r.status}`);
  return r.json();
}

// The day placed by server (DCI-103). frontend/static.json lists every
// value of the three parameters so the hosted build has each combination.
export const TOPOLOGY_DAYS = ["day", "the-split-gang"];

export async function fetchTopology(
  day: string,
  placement: string,
  consolidate: boolean,
): Promise<TopologyResponse> {
  const q = `&day=${day}&placement=${placement}&consolidate=${consolidate ? "on" : "off"}`;
  const r = await apiFetch(url("/topology") + q);
  if (!r.ok) throw new Error(`topology ${r.status}`);
  return r.json();
}

// The day under a power budget (DCI-128). static.json lists the same
// budgets and policies; a backend test keeps them equal.
export const BUDGET_CHOICES = [50, 60, 70, 80, 90, 100];
export const POWER_POLICIES = ["marginal", "equal", "cap", "borrowers", "weighted"];

export async function fetchPower(budgetPct: number, policy: string): Promise<PowerResponse> {
  const r = await apiFetch(`${BASE}/power?budget_pct=${budgetPct}&policy=${policy}`);
  if (!r.ok) throw new Error(`power ${r.status}`);
  return r.json();
}

// An owner that keeps coming back (TI-054). The default day is a GET, which
// the hosted build snapshots; any other choice is a POST, which the hosted
// build answers by running the engine in the browser.
export const THRASH_DEFAULT: ThrashInput = {
  period: 30,
  ownerMinutes: 10,
  checkpoint: 30,
  restart: 2,
  minRuntime: 0,
  grace: 0,
};

export async function fetchThrash(q: ThrashInput): Promise<ThrashResponse> {
  const isDefault = (Object.keys(THRASH_DEFAULT) as (keyof ThrashInput)[]).every(
    (k) => q[k] === THRASH_DEFAULT[k],
  );
  const r = await (isDefault
    ? apiFetch(url("/thrash"))
    : apiFetch(url("/thrash"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(q),
      }));
  if (!r.ok) throw new Error(`thrash ${r.status}`);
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

// A reader's own scenario through the same scheduler (the labs). Same
// endpoint as the trace, by POST; the GET above is unchanged.
export async function runSchedule(scenario: Scenario): Promise<RunResponse> {
  const r = await apiFetch(url("/schedule"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!r.ok) throw new Error(`schedule ${r.status}`);
  return r.json();
}

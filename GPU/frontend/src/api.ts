import { apiFetch, isStatic } from "@twinsim/twin-ui";
import { getLevel } from "./level";
import type {
  Atlas,
  DieAnatomy,
  GpuProfile,
  HostLinkEntry,
  LessonTour,
  LiveSessionInfo,
  LiveState,
  Measurements,
  MoeParams,
  MoeResponse,
  NumericsParams,
  NumericsResponse,
  NumericsStudy,
  PdnLadder,
  PdnView,
  SessionSummary,
  SimulateResponse,
  TuneResult,
  Workload,
} from "./types";

const BASE = "/api";

// Static hosting (docs/STATIC_HOSTING.md): with no backend there is no live
// capture — no SSE stream, no session store. The hosted site ships the golden
// lesson recordings instead, and the Live tab lists those as its recordings.
// `hosted` is false in every normal build, so dev behavior is unchanged.
export const hosted: boolean = isStatic;
const LOCAL_ONLY = "Live capture runs only against a local backend";

// Prose-bearing requests carry the reader's level; the backend
// resolves server-side, so the wire types are unchanged.
function lv(): string {
  return `?level=${getLevel()}`;
}

export async function fetchDefaultProfile(): Promise<GpuProfile> {
  const r = await apiFetch(`${BASE}/profiles/default`);
  if (!r.ok) throw new Error(`profiles/default ${r.status}`);
  return r.json();
}

export async function fetchProfiles(): Promise<GpuProfile[]> {
  const r = await apiFetch(`${BASE}/profiles`);
  if (!r.ok) throw new Error(`profiles ${r.status}`);
  return r.json();
}

// TI-001: which profiles can start a matmul with its operands on the host.
export async function fetchHostLinks(): Promise<HostLinkEntry[]> {
  const r = await apiFetch(`${BASE}/host-links`);
  if (!r.ok) throw new Error(`host-links ${r.status}`);
  return r.json();
}

// spec_30: the profile↔die pairs + deviceMatch substrings, served as data
// so the frontend hardcodes nothing.
export async function fetchAtlas(): Promise<Atlas> {
  const r = await apiFetch(`${BASE}/atlas`);
  if (!r.ok) throw new Error(`atlas ${r.status}`);
  return r.json();
}

export async function fetchAnatomies(): Promise<DieAnatomy[]> {
  const r = await apiFetch(`${BASE}/anatomy${lv()}`);
  if (!r.ok) throw new Error(`anatomy ${r.status}`);
  return r.json();
}

// -- Live CUDA co-browsing (spec_08) ------------------------------------------

export async function startLiveSession(name: string): Promise<LiveSessionInfo> {
  if (hosted) throw new Error(LOCAL_ONLY);
  const r = await apiFetch(`${BASE}/live/session`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (!r.ok) throw new Error(`live/session ${r.status}`);
  return r.json();
}

export async function stopLiveSession(): Promise<void> {
  if (hosted) throw new Error(LOCAL_ONLY);
  const r = await apiFetch(`${BASE}/live/session`, { method: "DELETE" });
  if (!r.ok) throw new Error(`live/session ${r.status}`);
}

export async function fetchLiveSessions(): Promise<LiveSessionInfo[]> {
  if (hosted) {
    // The shipped recordings: one per lesson the guided tour replays.
    const tour = await fetchLessonTour();
    const ids = [...new Set(tour.steps.map((st) => st.lessonId))];
    return Promise.all(
      ids.map(async (id) => ({
        id,
        name: id.replace(/_/g, " "),
        eventCount: (await fetchTourRecording(id)).length, // frames, hosted
        active: false,
      })),
    );
  }
  const r = await apiFetch(`${BASE}/live/sessions`);
  if (!r.ok) throw new Error(`live/sessions ${r.status}`);
  return r.json();
}

export async function fetchLiveTrace(
  id: string,
  asProfile?: string | null, // spec_28: remap the replay onto a fleet die
): Promise<LiveState[]> {
  if (hosted) return fetchTourRecording(id, asProfile);
  const q = asProfile ? `?asProfile=${encodeURIComponent(asProfile)}` : "";
  const r = await apiFetch(
    `${BASE}/live/sessions/${encodeURIComponent(id)}/trace${q}`,
  );
  if (!r.ok) throw new Error(`live trace ${r.status}`);
  const body = await r.json();
  return body.trace as LiveState[];
}

export function liveStreamUrl(): string {
  return `${BASE}/live/stream`;
}

export async function deleteLiveSession(id: string): Promise<void> {
  if (hosted) throw new Error(LOCAL_ONLY);
  const r = await apiFetch(`${BASE}/live/sessions/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (!r.ok) throw new Error(`delete session ${r.status}`);
}

export function sessionDownloadUrl(id: string): string {
  return `${BASE}/live/sessions/${encodeURIComponent(id)}/download`;
}

export function sessionCsvUrl(id: string): string {
  return `${BASE}/live/sessions/${encodeURIComponent(id)}/events.csv`;
}

export async function fetchSessionSummary(id: string): Promise<SessionSummary> {
  if (hosted) throw new Error(LOCAL_ONLY);
  const r = await apiFetch(`${BASE}/live/sessions/${encodeURIComponent(id)}/summary`);
  if (!r.ok) throw new Error(`summary ${r.status}`);
  return r.json();
}

export async function importLiveSession(
  name: string,
  jsonl: string,
): Promise<LiveSessionInfo> {
  if (hosted) throw new Error(LOCAL_ONLY);
  const r = await apiFetch(`${BASE}/live/import`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, jsonl }),
  });
  if (!r.ok) throw new Error(`import ${r.status}`);
  return r.json();
}

export async function fetchMeasurements(): Promise<Measurements> {
  const r = await apiFetch(`${BASE}/measurements`);
  if (!r.ok) throw new Error(`measurements ${r.status}`);
  return r.json();
}

export async function fetchLessonTour(): Promise<LessonTour> {
  // spec_29: the tour carries prose, so it rides the reading level.
  const r = await apiFetch(`${BASE}/tour${lv()}`);
  if (!r.ok) throw new Error(`tour ${r.status}`);
  return r.json();
}

export async function fetchTourRecording(
  lessonId: string,
  asProfile?: string | null, // spec_28
): Promise<LiveState[]> {
  const q = asProfile ? `&asProfile=${encodeURIComponent(asProfile)}` : "";
  const r = await apiFetch(
    `${BASE}/tour/recording?lesson=${encodeURIComponent(lessonId)}${q}`,
  );
  if (!r.ok) throw new Error(`tour recording ${r.status}`);
  return (await r.json()).trace as LiveState[];
}

export async function simulate(
  profile: GpuProfile,
  workload: Workload,
): Promise<SimulateResponse> {
  const r = await apiFetch(`${BASE}/simulate${lv()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, workload }),
  });
  if (!r.ok) throw new Error(`simulate ${r.status}`);
  return r.json();
}

// DCI-005: search tile size x double buffering x execution for one matmul.
export async function tune(
  profile: GpuProfile,
  workload: Workload,
): Promise<TuneResult> {
  const r = await apiFetch(`${BASE}/tune`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, workload }),
  });
  if (!r.ok) throw new Error(`tune ${r.status}`);
  return r.json();
}

// DCI-118: which profiles carry a power-delivery ladder, and the what-if
// full-die edge on one of them (POST so static hosting runs the engine).
export async function fetchPdnLadders(): Promise<PdnLadder[]> {
  const r = await apiFetch(`${BASE}/pdn/ladders`);
  if (!r.ok) throw new Error(`pdn/ladders ${r.status}`);
  return r.json();
}

export async function fetchPdnView(profile: string, rampNs: number): Promise<PdnView> {
  const r = await apiFetch(`${BASE}/pdn`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, rampNs }),
  });
  if (!r.ok) throw new Error(`pdn ${r.status}`);
  return r.json();
}

// DCI-208: one mixture-of-experts layer on the two dies, plus the scale table.
export async function fetchMoe(
  profile: GpuProfile,
  workload: Workload,
  moe: MoeParams,
): Promise<MoeResponse> {
  const r = await apiFetch(`${BASE}/moe${lv()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, workload, moe }),
  });
  if (!r.ok) throw new Error(`moe ${r.status}`);
  return r.json();
}

// DCI-388: the trace's own additions replayed with rounded arithmetic, and the
// seeded study of longer sums (a GET, so static hosting serves a snapshot).
export async function fetchNumerics(
  profile: GpuProfile,
  workload: Workload,
  numerics: NumericsParams,
): Promise<NumericsResponse> {
  const r = await apiFetch(`${BASE}/numerics`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, workload, numerics }),
  });
  if (!r.ok) throw new Error(`numerics ${r.status}`);
  return r.json();
}

export async function fetchNumericsStudy(): Promise<NumericsStudy> {
  const r = await apiFetch(`${BASE}/numerics/study`);
  if (!r.ok) throw new Error(`numerics/study ${r.status}`);
  return r.json();
}

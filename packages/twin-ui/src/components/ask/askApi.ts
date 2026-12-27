// The Ask panel's two requests (backend: twinkit/ask.py).
//
// `fetchAskStatus` is the gate. On the static site there is no backend to
// hold a key, so it answers "off" without making a request at all; with a
// backend it asks GET /api/ask/status once per page load. Any failure reads
// as off: an optional feature must never put an error on the page.
import { apiFetch, isStatic } from "../../staticApi";

export interface AskStatus {
  enabled: boolean;
  reason?: string;
  model?: string | null;
}

export interface AskFlag {
  code: string;
  detail: string;
}

export interface AskAnswer {
  answer: string;
  citations: { steps: number[]; sources: string[] };
  flags: AskFlag[];
  stepLabels: Record<string, string>;
  model: string;
}

export interface AskDeps {
  isStatic: boolean;
  fetch: (input: string, init?: RequestInit) => Promise<Response>;
}

const OFF: AskStatus = { enabled: false };

export async function readAskStatus(deps: AskDeps): Promise<AskStatus> {
  if (deps.isStatic) return OFF;
  try {
    const r = await deps.fetch("/api/ask/status");
    if (!r.ok) return OFF;
    const body = (await r.json()) as AskStatus;
    return body && body.enabled === true ? body : OFF;
  } catch {
    return OFF;
  }
}

let cached: Promise<AskStatus> | null = null;

/** One status request per page load, shared by every panel on the page. */
export function fetchAskStatus(): Promise<AskStatus> {
  if (cached === null) cached = readAskStatus({ isStatic, fetch: apiFetch });
  return cached;
}

/** Only the question, the step the reader is on and the reading level are
 * sent. No name, no id, no history. */
export async function postAsk(
  question: string,
  step: number | null,
  level: number,
): Promise<AskAnswer> {
  const r = await apiFetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, step, level }),
  });
  if (!r.ok) {
    let detail = `The assistant could not answer (${r.status}).`;
    try {
      const body = (await r.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // keep the generic message
    }
    throw new Error(detail);
  }
  return (await r.json()) as AskAnswer;
}

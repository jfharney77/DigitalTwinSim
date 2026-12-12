/**
 * shareLink — a run in the URL hash: `#run=1.<payload>&t=<tick>&sel=<region>`.
 *
 * The payload is the twin's own `simulate` request body, as canonical JSON
 * (the key order `staticApi` hashes), deflated and base64url-encoded. The
 * engines are pure, so the body is the run; `t` is the trace index the
 * reader was looking at and `sel` the selected region.
 *
 * A hash is untrusted input. Decoding checks every limit before it parses
 * anything, never evaluates or renders what it finds, and gives back plain
 * JSON that the caller sends through the twin's ordinary request path, where
 * the model's own validation accepts or refuses it.
 */
import { canonical } from "./staticApi.ts";

/** The format version this build writes and reads. */
export const RUN_VERSION = 1;
/** Longest payload (the base64url text) a link may carry. */
export const MAX_PAYLOAD_CHARS = 8192;
/** Largest request body, as UTF-8 JSON, a link may inflate to. */
export const MAX_BODY_BYTES = 65536;

const SEL = /^[a-z0-9-]{1,40}$/;
const PREFIX = "#run=";

export interface SharedRun { v: 1; body: unknown; t?: number; sel?: string }

export type DecodeFailure = "not-a-run" | "malformed" | "oversize" | "version";
export type DecodeResult = { ok: true; run: SharedRun } | { ok: false; reason: DecodeFailure };

/** True when the hash is a shared-run link (whether or not it is a good one). */
export function isRunHash(hash: string): boolean {
  return hash.startsWith(PREFIX);
}

function toBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromBase64Url(text: string): Uint8Array {
  const binary = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) out[i] = binary.charCodeAt(i);
  return out;
}

type StreamCtor = new (format: string) => { readable: ReadableStream<Uint8Array>; writable: WritableStream<Uint8Array> };

function streamCtor(name: "CompressionStream" | "DecompressionStream"): StreamCtor | null {
  const ctor = (globalThis as Record<string, unknown>)[name];
  return typeof ctor === "function" ? (ctor as StreamCtor) : null;
}

/** Push bytes through a (de)compression stream, stopping once `cap` bytes came out. */
async function pump(ctor: StreamCtor, input: Uint8Array, cap: number): Promise<Uint8Array | "oversize"> {
  const stream = new ctor("deflate-raw");
  const writer = stream.writable.getWriter();
  // A refused write surfaces on the reader; these must not go unhandled.
  writer.write(input).catch(() => {});
  writer.close().catch(() => {});
  const reader = stream.readable.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.length;
    if (total > cap) {
      reader.cancel().catch(() => {});
      return "oversize";
    }
    chunks.push(value);
  }
  const out = new Uint8Array(total);
  let at = 0;
  for (const c of chunks) { out.set(c, at); at += c.length; }
  return out;
}

/** Thrown by `encodeRun` when the run does not fit in a link. */
export class RunTooLarge extends Error {
  readonly size: number;
  readonly limit: number;
  constructor(size: number, limit: number, what: string) {
    super(`${what}: ${size} over the limit of ${limit}`);
    this.name = "RunTooLarge";
    this.size = size;
    this.limit = limit;
  }
}

/**
 * The hash for a run: `#run=1.<payload>` and, when given, `&t=` and `&sel=`.
 * The same body gives the same link whatever order its keys were written in.
 * Where the browser has no `CompressionStream` the body rides uncompressed
 * (`#run=1u.<payload>`) under the same limits.
 */
export async function encodeRun(run: SharedRun): Promise<string> {
  const json = JSON.stringify(canonical(run.body));
  const bytes = new TextEncoder().encode(json);
  if (bytes.length > MAX_BODY_BYTES) throw new RunTooLarge(bytes.length, MAX_BODY_BYTES, "request body in bytes");
  const ctor = streamCtor("CompressionStream");
  let tag = `${RUN_VERSION}u`;
  let packed: Uint8Array = bytes;
  if (ctor) {
    const deflated = await pump(ctor, bytes, Number.MAX_SAFE_INTEGER);
    if (deflated !== "oversize") { packed = deflated; tag = `${RUN_VERSION}`; }
  }
  const payload = toBase64Url(packed);
  if (payload.length > MAX_PAYLOAD_CHARS) throw new RunTooLarge(payload.length, MAX_PAYLOAD_CHARS, "link payload in characters");
  let hash = `${PREFIX}${tag}.${payload}`;
  if (run.t !== undefined) {
    if (!Number.isSafeInteger(run.t) || run.t < 0) throw new RangeError("t must be a non-negative integer");
    hash += `&t=${run.t}`;
  }
  if (run.sel !== undefined && SEL.test(run.sel)) hash += `&sel=${run.sel}`;
  return hash;
}

/** `decodeRun` with the reason a link was refused. Never throws. */
export async function decodeRunDetailed(hash: string): Promise<DecodeResult> {
  const fail = (reason: DecodeFailure): DecodeResult => ({ ok: false, reason });
  try {
    if (typeof hash !== "string" || !isRunHash(hash)) return fail("not-a-run");
    // Every limit below is checked on the text, before anything is decoded.
    const parts = hash.slice(PREFIX.length).split("&");
    const head = parts[0];
    const dot = head.indexOf(".");
    if (dot <= 0) return fail("malformed");
    const tag = head.slice(0, dot);
    const payload = head.slice(dot + 1);
    if (!/^[0-9]{1,6}u?$/.test(tag)) return fail("malformed");
    if (tag !== `${RUN_VERSION}` && tag !== `${RUN_VERSION}u`) return fail("version");
    if (payload.length > MAX_PAYLOAD_CHARS) return fail("oversize");
    if (!/^[A-Za-z0-9_-]+$/.test(payload)) return fail("malformed");
    const run: SharedRun = { v: 1, body: null };
    const seen = new Set<string>();
    for (const part of parts.slice(1)) {
      const eq = part.indexOf("=");
      const key = eq < 0 ? part : part.slice(0, eq);
      const value = eq < 0 ? "" : part.slice(eq + 1);
      if (seen.has(key)) return fail("malformed");
      seen.add(key);
      if (key === "t") {
        if (!/^(0|[1-9][0-9]{0,14})$/.test(value)) return fail("malformed");
        run.t = Number(value);
      } else if (key === "sel") {
        if (!SEL.test(value)) return fail("malformed");
        run.sel = value;
      } else return fail("malformed");
    }
    const packed = fromBase64Url(payload);
    let bytes: Uint8Array;
    if (tag.endsWith("u")) {
      if (packed.length > MAX_BODY_BYTES) return fail("oversize");
      bytes = packed;
    } else {
      const ctor = streamCtor("DecompressionStream");
      if (!ctor) return fail("malformed");
      // Inflated chunk by chunk and abandoned at the cap: a small payload
      // that expands without end costs at most one chunk past it.
      const inflated = await pump(ctor, packed, MAX_BODY_BYTES);
      if (inflated === "oversize") return fail("oversize");
      bytes = inflated;
    }
    const body: unknown = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    // A request body is a JSON object; a bare number or list is not a run.
    if (typeof body !== "object" || body === null || Array.isArray(body)) return fail("malformed");
    run.body = body;
    return { ok: true, run };
  } catch {
    return fail("malformed");
  }
}

/** The run a hash carries, or null for anything that is not a well-formed link. */
export async function decodeRun(hash: string): Promise<SharedRun | null> {
  const result = await decodeRunDetailed(hash);
  return result.ok ? result.run : null;
}

/**
 * Whether a decoded body has the top-level shape the app's own request has:
 * every field of `template` that is an object or a list must be one in
 * `body` too, and every number, string or boolean must be present with the
 * same type. Extra fields and everything nested are the server model's to
 * judge; this only keeps a body the app could not hold out of its state.
 */
export function sameTopLevelShape(template: unknown, body: unknown): boolean {
  const kind = (v: unknown) => (v === null ? "null" : Array.isArray(v) ? "array" : typeof v);
  if (kind(template) !== "object" || kind(body) !== "object") return false;
  const want = template as Record<string, unknown>;
  const got = body as Record<string, unknown>;
  for (const key of Object.keys(want)) {
    const k = kind(want[key]);
    if (k === "null" || k === "undefined") continue;
    if (!Object.prototype.hasOwnProperty.call(got, key) || kind(got[key]) !== k) return false;
  }
  return true;
}

/** Canonical JSON text of a body: equal text means the same request. */
export function runKey(body: unknown): string {
  return JSON.stringify(canonical(body));
}

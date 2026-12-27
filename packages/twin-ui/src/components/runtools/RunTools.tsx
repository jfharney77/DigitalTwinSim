import { useEffect, useRef, useState } from "react";
import type { CSSProperties } from "react";
import { csvFileName, traceToCsv } from "../../csv.ts";
import { MAX_PAYLOAD_CHARS, RunTooLarge, encodeRun, runKey } from "../../shareLink.ts";

// No stylesheet: the buttons sit in the app's own `.btnrow` and the notes
// use its `.mini`, so a frontend that never mounts these pays nothing.
const ROW: CSSProperties = { marginTop: 8, alignItems: "center" };
const NOTE: CSSProperties = { alignSelf: "center" };
const LINK_FIELD: CSSProperties = { flex: "1 1 240px", minWidth: 0, font: "inherit" };

function sizeText(bytes: number): string {
  if (bytes < 1000) return `${bytes} B`;
  if (bytes < 1e6) return `${(bytes / 1000).toFixed(bytes < 1e4 ? 1 : 0)} kB`;
  return `${(bytes / 1e6).toFixed(1)} MB`;
}

export interface DownloadCsvButtonProps {
  /** The component directory, e.g. `PhysicsXR`: file name and unit table. */
  twin: string;
  /** The guided scenario on screen, or null for the reader's own settings. */
  scenarioId?: string | null;
  /** The trace the page holds: one object per tick. */
  trace: readonly object[];
  /** The page's reading level, recorded in the file's comment lines. */
  level?: number;
  /**
   * The request body that produced the trace. Written whole, as one comment
   * line of JSON, so the file says exactly which run it is.
   */
  request?: unknown;
  /** Extra `# key: value` comment lines. */
  meta?: Record<string, string>;
}

function buildCsv(p: DownloadCsvButtonProps): string {
  return traceToCsv(p.trace as Record<string, unknown>[], {
    twin: p.twin,
    meta: {
      twin: p.twin,
      scenario: p.scenarioId ?? "custom (the reader's own settings)",
      ...(p.level === undefined ? {} : { "reading level": String(p.level) }),
      rows: String(p.trace.length),
      saved: new Date().toISOString(),
      units: "in each header, from the engine's checked unit table (twinkit/units.py)",
      ...(p.request === undefined ? {} : { request: runKey(p.request) }),
      ...p.meta,
    },
  });
}

/**
 * Saves the trace on screen as `<twin>-<scenario>.csv`: one row per tick, the
 * unit of each column in its header. The row count and the file size are
 * shown beside the button before anything is saved. No request is made.
 */
export function DownloadCsvButton(props: DownloadCsvButtonProps) {
  const { trace, twin, scenarioId } = props;
  const [bytes, setBytes] = useState<number | null>(null);
  const latest = useRef(props);
  latest.current = props;

  // Measured after the page has settled, not on every drag of a slider.
  useEffect(() => {
    setBytes(null);
    if (trace.length === 0) return;
    const id = window.setTimeout(() => {
      setBytes(new Blob([buildCsv(latest.current)]).size);
    }, 400);
    return () => clearTimeout(id);
  }, [trace]);

  const save = () => {
    // The byte-order mark makes spreadsheet programs read °C and µs as UTF-8.
    const blob = new Blob(["﻿", buildCsv(latest.current)], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = csvFileName(twin, scenarioId);
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  return (
    <>
      <button type="button" className="run-csv" onClick={save} disabled={trace.length === 0}>
        Download CSV
      </button>
      <span className="mini run-csv-size" style={NOTE}>
        {trace.length === 0
          ? "no run yet"
          : `${trace.length.toLocaleString("en-US")} rows${bytes === null ? "" : ` · ${sizeText(bytes)}`}`}
      </span>
    </>
  );
}

export interface ShareButtonProps {
  /** The request body the app sends to `simulate`. */
  body: unknown;
  /** The playback cursor: an index into the trace. */
  t?: number;
  /** The selected region id, if any. */
  sel?: string | null;
}

type ShareStatus =
  | { kind: "idle" }
  | { kind: "copied"; chars: number }
  | { kind: "manual"; url: string }
  | { kind: "too-long"; over: number }
  | { kind: "failed" };

/**
 * Copies a link to this run at this tick. The link carries the whole request
 * in its hash (shareLink.ts), so opening it re-runs the same engine with the
 * same body. Its length is shown, because some mail and chat programs cut
 * long addresses; a run too long for a link says so instead.
 */
export function ShareButton({ body, t, sel }: ShareButtonProps) {
  const [status, setStatus] = useState<ShareStatus>({ kind: "idle" });
  // A status describes the run it was made from; a changed request retires
  // it. The cursor moving on does not, or the note would vanish during play.
  useEffect(() => setStatus({ kind: "idle" }), [body]);

  const copy = async () => {
    let hash: string;
    try {
      hash = await encodeRun({ v: 1, body, t, sel: sel ?? undefined });
    } catch (e) {
      setStatus(e instanceof RunTooLarge
        ? { kind: "too-long", over: Math.max(e.size - e.limit, 1) }
        : { kind: "failed" });
      return;
    }
    const url = window.location.origin + window.location.pathname + window.location.search + hash;
    try {
      await navigator.clipboard.writeText(url);
      setStatus({ kind: "copied", chars: url.length });
    } catch {
      // No clipboard (an insecure origin, a refused permission): show the link.
      setStatus({ kind: "manual", url });
    }
  };

  return (
    <>
      <button type="button" className="run-share" onClick={() => void copy()}>
        Copy link to this moment
      </button>
      {status.kind === "manual" && (
        <input
          className="run-share-link"
          style={LINK_FIELD}
          readOnly
          aria-label="Link to this moment"
          value={status.url}
          onFocus={(e) => e.currentTarget.select()}
        />
      )}
      <span className="mini run-share-status" role="status" style={NOTE}>
        {status.kind === "copied" && `Link copied · ${status.chars.toLocaleString("en-US")} characters`}
        {status.kind === "manual" && `Copy the link from the box · ${status.url.length.toLocaleString("en-US")} characters`}
        {status.kind === "too-long" &&
          `This run is too long for a link: ${status.over.toLocaleString("en-US")} over the limit of ${MAX_PAYLOAD_CHARS.toLocaleString("en-US")}. Remove some events and try again.`}
        {status.kind === "failed" && "The link could not be made."}
      </span>
    </>
  );
}

export interface RunToolsProps extends DownloadCsvButtonProps {
  /** The request body the app sends to `simulate`. */
  scenario: unknown;
  /** The playback cursor: an index into the trace. */
  cursor: number;
  /** The selected region id, if any. */
  sel?: string | null;
  /** `useSharedRun().notice`: shown in the app's own error style. */
  notice?: string | null;
}

/**
 * The two things a reader can take away from a scenario app, in one row for
 * the playback card: the trace as a CSV file, and a link to this exact run
 * at this tick.
 */
export function RunTools({ scenario, cursor, sel, notice, ...csv }: RunToolsProps) {
  return (
    <>
      {notice && <div className="mini an-error run-notice" role="alert">{notice}</div>}
      <div className="btnrow run-tools" style={ROW}>
        <DownloadCsvButton request={scenario} {...csv} />
        <ShareButton body={scenario} t={cursor} sel={sel} />
      </div>
    </>
  );
}

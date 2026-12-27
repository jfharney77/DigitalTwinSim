// Twin map against a product photo (tools/photo_compare/README.md). The
// backend half is twinkit/photo_compare/routes.py, mounted on every twin by
// make_app. The panel shows nothing when the twin has no product to
// photograph, or when there is no backend (the static site never carries it).
import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../../staticApi";
import "./photocompare.css";
import { VERDICT_LABEL, setPhotoVerdicts } from "./verdicts";
import type { Verdict } from "./verdicts";

export type { Verdict };

export interface RegionVerdict {
  id: string;
  verdict: Verdict;
  photoLocation: string;
  note: string;
}

export interface PhotoCompareStatus {
  twin: string;
  hardware: boolean;
  reason: string | null;
  product: string | null;
  report: {
    date: string;
    provider: string;
    model: string;
    counts: Record<string, number>;
    unassessed: string[];
    result: {
      photoShowsProduct: boolean;
      photoView: string;
      mapRelation: string;
      regions: RegionVerdict[];
      unmodelled: { name: string; photoLocation: string; note: string }[];
      summary: string;
    };
  } | null;
  photo: {
    url: string;
    page: string | null;
    licenceClass: "open" | "reference";
    licence: string | null;
    author: string | null;
    view: string | null;
    local: boolean;
  } | null;
  provider: { configured: boolean; name: string | null; error: string | null } | null;
  run: { state: "idle" | "running" | "done" | "failed"; message?: string };
}

export interface PhotoComparisonProps {
  /** The twin's regions, so verdicts read with the map's own labels. */
  regions: { id: string; label?: string }[];
  /** Pin a region on the map when its verdict is clicked. */
  onSelect?: (id: string) => void;
  /** The API base; every twin's is /api. */
  base?: string;
}

// The order a reader wants: what disagrees first, then what agrees, then
// what this photo cannot say anything about.
const ORDER: Verdict[] = ["moved", "wrong_size", "wrong_count", "absent", "match", "not_visible", "not_physical"];
const FLAGGED = new Set<Verdict>(["moved", "wrong_size", "wrong_count", "absent"]);

function host(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export function PhotoComparison({ regions, onSelect, base = "/api" }: PhotoComparisonProps) {
  const [status, setStatus] = useState<PhotoCompareStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [stamp, setStamp] = useState(0);

  const load = useCallback(() => {
    apiFetch(`${base}/photo-compare`)
      .then((r) => (r.ok ? r.json() : null))
      .then((s: PhotoCompareStatus | null) => {
        setStatus(s);
        // Share the verdicts with any drawing that can show them (IsoView).
        setPhotoVerdicts(
          s?.report ? Object.fromEntries(s.report.result.regions.map((x) => [x.id, x.verdict])) : null,
        );
        if (s?.run.state === "done") setStamp(Date.now());
      })
      .catch(() => {
        setStatus(null);
        setPhotoVerdicts(null);
      });
  }, [base]);

  useEffect(load, [load]);

  // While a run is going, ask again every three seconds.
  useEffect(() => {
    if (status?.run.state !== "running") return;
    const t = window.setTimeout(load, 3000);
    return () => window.clearTimeout(t);
  }, [status, load]);

  const run = useCallback(
    (refresh: boolean) => {
      setError(null);
      apiFetch(`${base}/photo-compare/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh }),
      })
        .then(async (r) => {
          if (!r.ok) {
            const body = await r.json().catch(() => ({}));
            throw new Error(body.detail ?? `run ${r.status}`);
          }
          load();
        })
        .catch((e) => setError(String(e.message ?? e)));
    },
    [base, load],
  );

  if (!status || !status.hardware) return null;

  const label = (id: string) => regions.find((r) => r.id === id)?.label || id;
  const report = status.report;
  const photo = status.photo;
  const running = status.run.state === "running";
  const canRun = !!status.provider?.configured && !running;

  const groups = report
    ? ORDER.map((v) => ({ verdict: v, items: report.result.regions.filter((x) => x.verdict === v) })).filter(
        (g) => g.items.length > 0,
      )
    : [];

  return (
    <section className="an-panel pc-panel" aria-label="Compared with a photo">
      <h2>Compared with a photo</h2>

      {photo?.local && (
        <figure className="pc-photo">
          <img
            src={`${base}/photo-compare/photo?v=${stamp}`}
            alt={`Photo of the ${status.product ?? "product"} used for the comparison`}
            loading="lazy"
          />
          <figcaption className="mini">
            {photo.licenceClass === "open" ? (
              <>
                {photo.author ? `${photo.author}, ` : ""}
                {photo.licence}.{" "}
              </>
            ) : (
              <>Copyrighted photo, shown from a copy on this computer only. </>
            )}
            <a href={photo.page ?? photo.url} target="_blank" rel="noreferrer">
              Source: {host(photo.page ?? photo.url)} ↗
            </a>
          </figcaption>
        </figure>
      )}
      {photo && !photo.local && (
        <p className="mini">
          <a href={photo.page ?? photo.url} target="_blank" rel="noreferrer">
            The photo used, on {host(photo.page ?? photo.url)} ↗
          </a>
        </p>
      )}

      {report ? (
        <>
          <p className="an-desc">{report.result.summary}</p>
          {report.result.mapRelation !== "same_view" && (
            <p className="mini">
              {report.result.mapRelation === "logical_diagram"
                ? "The map is a diagram rather than a drawing of this view, so placement was judged loosely."
                : "The photo is taken from another side than the map, so placement was judged loosely."}
            </p>
          )}
          {groups.map((g) => (
            <details key={g.verdict} className="pc-group" open={FLAGGED.has(g.verdict)}>
              <summary>
                <span className={`pc-dot pc-${g.verdict}`} aria-hidden="true" />
                {VERDICT_LABEL[g.verdict]} ({g.items.length})
              </summary>
              <ul className="pc-list">
                {g.items.map((x) => (
                  <li key={x.id}>
                    {onSelect ? (
                      <button type="button" className="pc-region" onClick={() => onSelect(x.id)}>
                        {label(x.id)}
                      </button>
                    ) : (
                      <span className="pc-region">{label(x.id)}</span>
                    )}
                    {x.photoLocation && <span className="mini"> · {x.photoLocation}</span>}
                    {x.note && <div className="mini">{x.note}</div>}
                  </li>
                ))}
              </ul>
            </details>
          ))}
          {report.unassessed.length > 0 && (
            <p className="mini">Not answered by the model: {report.unassessed.map(label).join(", ")}.</p>
          )}
          {report.result.unmodelled.length > 0 && (
            <details className="pc-group" open>
              <summary>In the photo but not on the map ({report.result.unmodelled.length})</summary>
              <ul className="pc-list">
                {report.result.unmodelled.map((u) => (
                  <li key={u.name}>
                    <span className="pc-region">{u.name}</span>
                    {u.photoLocation && <span className="mini"> · {u.photoLocation}</span>}
                    {u.note && <div className="mini">{u.note}</div>}
                  </li>
                ))}
              </ul>
            </details>
          )}
          <p className="mini">
            Compared by {report.model} ({report.provider}) on {report.date}. This is one model&apos;s reading of one
            photo: check a disagreement against the product&apos;s documentation before changing the twin.
          </p>
        </>
      ) : (
        <p className="an-desc">
          This map has not been compared with a photo of the {status.product ?? "product"} yet.
        </p>
      )}

      <div className="pc-actions">
        <button type="button" className="primary" disabled={!canRun} onClick={() => run(false)}>
          {report ? "Compare again" : "Compare with a photo"}
        </button>
        <button type="button" disabled={!canRun} onClick={() => run(true)}>
          Search for a new photo
        </button>
      </div>
      {running && <p className="mini" role="status">{status.run.message ?? "Working"}…</p>}
      {status.run.state === "failed" && <p className="mini pc-error" role="alert">{status.run.message}</p>}
      {error && <p className="mini pc-error" role="alert">{error}</p>}
      {!status.provider?.configured && (
        <p className="mini">
          No model is set up on this server ({status.provider?.error ?? "unknown"}). Fill in
          tools/photo_compare/.env and restart the backend.
        </p>
      )}
      {status.provider?.configured && !running && (
        <p className="mini">Runs on {status.provider.name}. A comparison takes about a minute.</p>
      )}
    </section>
  );
}

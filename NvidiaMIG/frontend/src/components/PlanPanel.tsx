import { useEffect, useMemo, useRef, useState } from "react";
import { fetchPlanOptions, postPlan } from "../api";
import { useLevel } from "../level";
import { KIND_STYLE } from "./GpuView";
import type {
  PlanOptions,
  PlanPlacement,
  PlanResponse,
  PlanSide,
} from "../types";
import "../plan.css";

// "Try a layout" (DCI-049): pick GPU-instance profiles in order and see a
// naive first-fit allocator beside an exact planner. Every profile, start
// position, count and sentence comes from /api/plan; this file holds layout
// only. The worked examples arrive already computed with the options, so the
// headline case needs no second request; any other list is a POST.

// #plan opens the panel on the headline example; #plan=<exampleId> on another.
function planFromHash(): { open: boolean; example: string | null } {
  const m = window.location.hash.match(/^#plan(?:=([a-z0-9-]+))?$/i);
  return { open: m !== null, example: m?.[1] ?? null };
}

// Drawing units. One memory slice is one CELL wide, as on the map above.
const PAD = 2;
const LABEL_W = 25;
const CELL = 9;
const AXIS_H = 5;
const ROW_H = 8;
const GAP = 1.5;
const MONO = '"SF Mono", ui-monospace, "Cascadia Code", Menlo, monospace';
const ERROR = "#e0685a";
const TXT = "#cdd6e3";
const DIM = "#8fa0b8";

function describe(p: PlanPlacement): string {
  return p.start !== null
    ? `${p.profile} at position ${p.start}`
    : `${p.profile} refused: ${p.refusalText}`;
}

function PlanLanes({
  side,
  memorySlices,
  label,
}: {
  side: PlanSide | null;
  memorySlices: number;
  label: string;
}) {
  const rows = side?.placements ?? [];
  const width = PAD * 2 + LABEL_W + CELL * memorySlices;
  const laneY = (i: number) => PAD + AXIS_H + ROW_H + GAP * 2 + i * (ROW_H + GAP);
  const height = laneY(rows.length) + PAD - GAP;
  const x0 = PAD + LABEL_W;
  const cells = Array.from({ length: memorySlices }, (_, i) => i);
  const mem = KIND_STYLE.memory;
  const summary = side
    ? rows.length === 0
      ? "an empty GPU"
      : rows.map(describe).join("; ")
    : "no layout: no arrangement fits";
  return (
    <svg
      className="plan-lanes"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={`${label}: ${summary}`}
      style={{ fontFamily: MONO }}
    >
      <rect x={0} y={0} width={width} height={height} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.3} />
      <text x={PAD} y={PAD + 3.4} fill={DIM} fontSize={2.6}>
        memory slice
      </text>
      {cells.map((c) => (
        <text key={c} x={x0 + c * CELL + CELL / 2} y={PAD + 3.4} fill={DIM} fontSize={2.8} textAnchor="middle">
          {c}
        </text>
      ))}
      {/* The GPU's memory strip: everything that was placed, together. */}
      <text x={PAD} y={PAD + AXIS_H + ROW_H / 2 + 1.1} fill={TXT} fontSize={3}>
        GPU
      </text>
      {cells.map((c) => (
        <rect key={c} x={x0 + c * CELL + 0.3} y={PAD + AXIS_H} width={CELL - 0.6} height={ROW_H} fill="#111a28" stroke="#243246" strokeWidth={0.25} />
      ))}
      {rows
        .filter((p) => p.start !== null)
        .map((p) => (
          <g key={p.index}>
            <rect
              x={x0 + (p.start as number) * CELL + 0.3}
              y={PAD + AXIS_H}
              width={p.memorySlices * CELL - 0.6}
              height={ROW_H}
              rx={0.6}
              fill={mem.fill}
              stroke={mem.stroke}
              strokeWidth={0.35}
            />
            <text
              x={x0 + (p.start as number) * CELL + (p.memorySlices * CELL) / 2}
              y={PAD + AXIS_H + ROW_H / 2 + 1.1}
              fill={mem.text}
              fontSize={3}
              textAnchor="middle"
            >
              {p.index + 1}
            </text>
          </g>
        ))}
      {!side && (
        <text x={x0 + (CELL * memorySlices) / 2} y={PAD + AXIS_H + ROW_H / 2 + 1.1} fill={DIM} fontSize={3} textAnchor="middle">
          no layout
        </text>
      )}
      {/* One lane per request, in the order asked. */}
      {rows.map((p, i) => {
        const y = laneY(i);
        const refused = p.start === null;
        const at = refused ? (p.outlineStart ?? 0) : (p.start as number);
        return (
          <g key={p.index} className={refused ? "plan-lane plan-lane-refused" : "plan-lane"}>
            <text x={PAD} y={y + (refused ? 3.4 : ROW_H / 2 + 1.1)} fill={refused ? ERROR : TXT} fontSize={3}>
              {p.index + 1} {p.profile}
            </text>
            {refused && (
              <text x={PAD} y={y + 6.8} fill={ERROR} fontSize={2.6}>
                refused
              </text>
            )}
            <rect x={x0} y={y + ROW_H / 2 - 0.15} width={CELL * memorySlices} height={0.3} fill="#243246" />
            {refused ? (
              <rect
                x={x0 + at * CELL + 0.4}
                y={y + 0.4}
                width={p.memorySlices * CELL - 0.8}
                height={ROW_H - 0.8}
                rx={0.6}
                fill="none"
                stroke={ERROR}
                strokeWidth={0.5}
                strokeDasharray="1.6 1.1"
              />
            ) : (
              <>
                <rect
                  x={x0 + at * CELL + 0.3}
                  y={y}
                  width={p.memorySlices * CELL - 0.6}
                  height={ROW_H}
                  rx={0.6}
                  fill={mem.fill}
                  stroke={mem.stroke}
                  strokeWidth={0.35}
                />
                <text x={x0 + at * CELL + (p.memorySlices * CELL) / 2} y={y + ROW_H / 2 + 1.1} fill={mem.text} fontSize={3} textAnchor="middle">
                  @{at}
                </text>
              </>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function Side({
  title,
  side,
  result,
  emptyText,
}: {
  title: string;
  side: PlanSide | null;
  result: PlanResponse;
  emptyText: string;
}) {
  const unsupported = side?.stranded.refused.filter((r) => r.reason === "unsupported") ?? [];
  return (
    <section className="plan-side">
      <h4>{title}</h4>
      <PlanLanes side={side} memorySlices={result.memorySlices} label={title} />
      {side ? (
        <>
          {side.placements.length > 0 && (
            <ul className="plan-placements">
              {side.placements.map((p) => (
                <li key={p.index} className={p.start === null ? "plan-refused" : undefined}>
                  {describe(p)}
                </li>
              ))}
            </ul>
          )}
          <dl className="plan-stranded">
            <div>
              <dt>Memory slices free</dt>
              <dd>
                {side.stranded.freeMemorySlices} of {result.memorySlices}
              </dd>
            </div>
            <div>
              <dt>SM slices free</dt>
              <dd>
                {side.stranded.freeSmSlices} of {result.smSlices}
              </dd>
            </div>
            <div>
              <dt>Can still be created</dt>
              <dd>{side.stranded.creatable.join(", ") || "nothing"}</dd>
            </div>
            {side.stranded.blockedByPlacement.length > 0 && (
              <div className="plan-blocked">
                <dt>Slices free, still refused</dt>
                <dd>{side.stranded.blockedByPlacement.join(", ")}</dd>
              </div>
            )}
            {unsupported.length > 0 && (
              <div>
                <dt>Not shown as supported by the source the twin read</dt>
                <dd>{unsupported.map((r) => r.profile).join(", ")}</dd>
              </div>
            )}
          </dl>
        </>
      ) : (
        <p className="plan-none">{emptyText}</p>
      )}
    </section>
  );
}

export function PlanPanel() {
  const level = useLevel();
  const [options, setOptions] = useState<PlanOptions | null>(null);
  const [requests, setRequests] = useState<string[] | null>(null);
  const [result, setResult] = useState<PlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const heading = useRef<HTMLHeadingElement | null>(null);
  const section = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let stale = false;
    fetchPlanOptions()
      .then((o) => {
        if (stale) return;
        setOptions(o);
        // The first load picks the example the address names, or the headline.
        setRequests((current) => {
          if (current !== null) return current;
          const wanted = planFromHash().example;
          const example = o.examples.find((e) => e.id === wanted) ?? o.examples[0];
          return example ? example.requests : [];
        });
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level]);

  const key = requests ? requests.join(",") : null;
  const example = useMemo(
    () => options?.examples.find((e) => e.requests.join(",") === key) ?? null,
    [options, key],
  );

  // A worked example is already computed (and re-leveled with the options);
  // any other list goes to the backend's planner.
  useEffect(() => {
    if (!options || requests === null) return;
    if (example) {
      setResult(example.result);
      setError(null);
      return;
    }
    let stale = false;
    postPlan(requests)
      .then((r) => {
        if (stale) return;
        setResult(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [options, key]);

  // #plan and #plan=<example> bring the panel into view and move focus to it.
  const arrived = options !== null;
  useEffect(() => {
    if (!arrived) return;
    const go = () => {
      const h = planFromHash();
      if (!h.open) return;
      const wanted = options?.examples.find((e) => e.id === h.example);
      if (wanted) setRequests(wanted.requests);
      section.current?.scrollIntoView({ block: "start" });
      heading.current?.focus({ preventScroll: true });
    };
    go();
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [arrived]);

  if (error && !options) {
    return (
      <section className="an-card plan-panel" id="plan">
        <div className="mini an-error">{error}</div>
      </section>
    );
  }
  if (!options || requests === null) return null;

  const full = requests.length >= options.maxRequests;
  const move = (i: number, by: number) => {
    const next = [...requests];
    const [item] = next.splice(i, 1);
    next.splice(i + by, 0, item);
    setRequests(next);
  };

  return (
    <section className="an-card plan-panel" id="plan" ref={section} aria-labelledby="plan-title">
      <h3 id="plan-title" className="plan-title" tabIndex={-1} ref={heading}>
        {options.title}
      </h3>
      <p className="plan-intro">{options.intro}</p>

      <div className="plan-builder">
        <div className="plan-group" role="group" aria-labelledby="plan-examples-label">
          <span id="plan-examples-label" className="plan-label">
            Worked cases
          </span>
          <div className="btnrow">
            {options.examples.map((e) => (
              <button
                key={e.id}
                className={example?.id === e.id ? "active" : undefined}
                aria-pressed={example?.id === e.id}
                onClick={() => setRequests(e.requests)}
              >
                {e.label}
              </button>
            ))}
          </div>
        </div>

        <div className="plan-group" role="group" aria-labelledby="plan-add-label">
          <span id="plan-add-label" className="plan-label">
            Add a request ({requests.length} of {options.maxRequests} used)
          </span>
          <div className="btnrow">
            {options.profiles.map((p) => (
              <button key={p.name} disabled={full} onClick={() => setRequests([...requests, p.name])}>
                Add {p.name}
              </button>
            ))}
          </div>
        </div>

        <div className="plan-group">
          <span id="plan-requests-label" className="plan-label">
            Requests, in the order asked
          </span>
          {requests.length === 0 ? (
            <p className="plan-none">No requests yet. The GPU is empty.</p>
          ) : (
            <ol className="plan-requests" aria-labelledby="plan-requests-label">
              {requests.map((name, i) => (
                <li key={`${i}-${name}`}>
                  <span className="plan-req-name">{name}</span>
                  <span className="plan-req-actions">
                    <button
                      disabled={i === 0}
                      aria-label={`Earlier: move ${name}, request ${i + 1}, one place earlier`}
                      onClick={() => move(i, -1)}
                    >
                      Earlier
                    </button>
                    <button
                      disabled={i === requests.length - 1}
                      aria-label={`Later: move ${name}, request ${i + 1}, one place later`}
                      onClick={() => move(i, 1)}
                    >
                      Later
                    </button>
                    <button
                      aria-label={`Remove ${name}, request ${i + 1}`}
                      onClick={() => setRequests(requests.filter((_, j) => j !== i))}
                    >
                      Remove
                    </button>
                  </span>
                </li>
              ))}
            </ol>
          )}
          {requests.length > 0 && (
            <button className="plan-clear" onClick={() => setRequests([])}>
              Clear all
            </button>
          )}
        </div>
      </div>

      {error && <div className="mini an-error">{error}</div>}

      {result && (
        <div className="plan-results" aria-live="polite">
          <h4 className="plan-verdict">{result.verdictTitle}</h4>
          <p className="plan-verdict-text">
            {result.verdictText}
            {result.cannotText ? ` ${result.cannotText}` : ""}
          </p>
          <div className="plan-sides">
            <Side
              title="First-fit, a naive allocator"
              side={result.firstFit}
              result={result}
              emptyText=""
            />
            <Side
              title="Planner, an exact search"
              side={result.planner}
              result={result}
              emptyText="Nothing to draw: no arrangement of these requests fits."
            />
          </div>
          <p className="plan-caption">
            Columns are memory-slice positions 0 to {result.memorySlices - 1}. The top row is the
            GPU with everything that was placed, numbered by request. A dashed outline is a
            refused request, drawn at the lowest position its profile may start at.
          </p>
        </div>
      )}

      <table className="plan-table">
        <caption>What each profile takes, and where it may start</caption>
        <thead>
          <tr>
            <th scope="col">Profile</th>
            <th scope="col">SM slices</th>
            <th scope="col">Memory slices</th>
            <th scope="col">May start at</th>
          </tr>
        </thead>
        <tbody>
          {options.profiles.map((p) => (
            <tr key={p.name}>
              <th scope="row">{p.name}</th>
              <td>
                {p.smSlices} of {options.smSlices}
              </td>
              <td>
                {p.memorySlices} of {options.memorySlices}
              </td>
              <td>{p.starts.join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="plan-notes">
        <p>{options.naiveNote}</p>
        <p>{options.supportedNote}</p>
        <p>{options.scope}</p>
        <p className="plan-sources">
          Sources:{" "}
          {options.sources.map((s, i) => (
            <span key={s.url}>
              {i > 0 ? " · " : ""}
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            </span>
          ))}
        </p>
      </div>
    </section>
  );
}

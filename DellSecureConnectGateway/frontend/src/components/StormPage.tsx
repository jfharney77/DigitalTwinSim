import { useEffect, useState } from "react";
import { fetchAnatomy, fetchStorm } from "../api";
import { useLevel } from "../level";
import type { GatewayMap, StormResponse, StormResult } from "../types";
import { PathView } from "./PathView";

// The alert-storm scenario (backend/app/storm.py). Every number here was
// computed by the backend: the sliders only pick among the runs it sent.

const minutes = (m: number) =>
  m < 10 ? `${m.toFixed(1)} min` : `${Math.round(m).toLocaleString()} min`;

const VERDICT: Record<StormResult["boundBy"], string> = {
  collection:
    "Collection-bound. The link clears each wave of collections before the next one lands, so more collections at once would shorten the wait and a faster uplink would hardly change it.",
  upload:
    "Upload-bound. Collections finish faster than the link can carry them, so a faster uplink would shorten the wait and more collections at once would not.",
};

function Chart({
  shown,
  reference,
  alerts,
}: {
  shown: StormResult;
  reference: StormResult | null;
  alerts: number;
}) {
  const W = 720;
  const H = 280;
  const left = 46;
  const bottom = 34;
  const end = Math.max(shown.lastCaseMin, reference?.lastCaseMin ?? 0) * 1.04;
  const x = (t: number) => left + (t / end) * (W - left - 14);
  const y = (n: number) => H - bottom - (n / alerts) * (H - bottom - 14);
  // Cases open in steps: flat until a collection lands, then up.
  const path = (r: StormResult) =>
    r.timeline
      .map(([t, n], i) => (i === 0 ? `M ${x(t)} ${y(n)}` : `H ${x(t)} V ${y(n)}`))
      .join(" ") + ` H ${x(end)}`;
  return (
    <svg
      className="storm-chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Cases open against minutes. The last of ${shown.cases} cases opens after ${minutes(shown.lastCaseMin)}.`}
    >
      {[0, 0.5, 1].map((f) => (
        <g key={f}>
          <text x={left - 6} y={y(f * alerts) + 4} textAnchor="end" fill="var(--dell-muted, var(--txt-dim))" fontSize={11}>
            {Math.round(f * alerts)}
          </text>
          <text x={x((f * end) / 1.04)} y={H - 16} textAnchor="middle" fill="var(--dell-muted, var(--txt-dim))" fontSize={11}>
            {Math.round((f * end) / 1.04)}
          </text>
        </g>
      ))}
      <text x={(W + left) / 2} y={H - 2} textAnchor="middle" fill="var(--dell-muted, var(--txt-dim))" fontSize={11}>
        minutes since the alerts began
      </text>
      {reference && (
        <path d={path(reference)} fill="none" stroke="var(--dell-muted, var(--txt-dim))" strokeWidth={1.5} strokeDasharray="5 4" />
      )}
      <path d={path(shown)} fill="none" stroke="var(--dell-blue, var(--accent))" strokeWidth={2.5} />
    </svg>
  );
}

export function StormPage() {
  const [data, setData] = useState<StormResponse | null>(null);
  const [anatomy, setAnatomy] = useState<GatewayMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ci, setCi] = useState<number | null>(null);
  const [bi, setBi] = useState<number | null>(null);
  const [grouped, setGrouped] = useState(false);
  const [step, setStep] = useState(0);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchStorm(), fetchAnatomy()])
      .then(([s, an]) => {
        setData(s);
        setAnatomy(an);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  if (!data) {
    return (
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
      </div>
    );
  }

  const { config, concurrencyChoices, uplinkChoices, runs, trace } = data;
  const c = concurrencyChoices[ci ?? concurrencyChoices.indexOf(config.concurrency)];
  const b = uplinkChoices[bi ?? uplinkChoices.indexOf(config.uplinkMbps)];
  const run = (cc: number, bb: number) =>
    runs.find((r) => r.concurrency === cc && r.uplinkMbps === bb)!.result;
  const shown = grouped
    ? data.grouped.find((r) => r.uplinkMbps === b)!.result
    : run(c, b);
  const isDefault = !grouped && c === config.concurrency && b === config.uplinkMbps;
  const reference = isDefault ? null : run(config.concurrency, config.uplinkMbps);
  const state = trace[step];

  return (
    <>
      <div className="an-hero">
        <h2>{data.title}</h2>
        <p>
          How long until the last affected server has a case, and what sets that
          wait. The collection size is illustrative; the collection time and the
          number run at once are estimates.
        </p>
      </div>
      <div className="stage">
        <div className="an-card">
          <p className="storm-verdict">
            {grouped ? "One collection for the whole storm. " : `${VERDICT[shown.boundBy]} `}
            The last case opens after <strong>{minutes(shown.lastCaseMin)}</strong>.
          </p>
          {!grouped && (
            <p className="storm-verdict">
              With {c} at once, a 100 Mbit/s uplink instead of 20 takes the last
              case from {run(c, 20).lastCaseMin.toFixed(1)} to{" "}
              {run(c, 100).lastCaseMin.toFixed(1)} min.
            </p>
          )}
          <Chart shown={shown} reference={reference} alerts={config.alerts} />
          <div className="mini">
            Cases open against time: {c} at once on {b} Mbit/s
            {reference &&
              `; dashed, ${config.concurrency} at once on ${config.uplinkMbps} Mbit/s for comparison`}
            .
          </div>
          {!grouped && (
            <table className="storm-table">
              <thead>
                <tr>
                  <th>Uplink</th>
                  <th>Last case, {c} at once</th>
                  <th>Set by</th>
                </tr>
              </thead>
              <tbody>
                {uplinkChoices.map((u) => (
                  <tr key={u} className={u === b ? "current" : ""}>
                    <td>{u} Mbit/s</td>
                    <td>{run(c, u).lastCaseMin.toFixed(1)} min</td>
                    <td>{run(c, u).boundBy === "collection" ? "collections" : "uplink"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <div className="an-card">
          {anatomy && state && (
            <PathView
              anatomy={anatomy}
              active={new Set(state.activeRegions)}
              activeFlows={new Set(state.activeFlows)}
            />
          )}
          {state && (
            <>
              <div className="session-desc">
                <strong>{state.label}.</strong> {state.description}
              </div>
              <div className="btnrow">
                <button onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0}>
                  Back
                </button>
                <button onClick={() => setStep(Math.min(trace.length - 1, step + 1))} disabled={step === trace.length - 1}>
                  Next
                </button>
              </div>
              <div className="mini storm-moment">
                The trace is the default storm: {config.concurrency} collections
                at once on {config.uplinkMbps} Mbit/s. Inbound connections from
                Dell {state.inboundConnectionsFromDell}, at minute{" "}
                {state.elapsedMinutes}.
              </div>
            </>
          )}
        </div>
        <div className="an-card">
          {data.notes.map((n) => (
            <p className="mini" key={n}>
              {n}
            </p>
          ))}
          <div className="an-sources">
            {data.sources.map((s) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            ))}
          </div>
        </div>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>The gateway and the link</h2>
          <label className="field">
            Collections at once: {c}
            <input
              type="range"
              min={0}
              max={concurrencyChoices.length - 1}
              value={concurrencyChoices.indexOf(c)}
              disabled={grouped}
              onChange={(e) => setCi(Number(e.target.value))}
            />
          </label>
          <label className="field">
            Uplink: {b} Mbit/s
            <input
              type="range"
              min={0}
              max={uplinkChoices.length - 1}
              value={uplinkChoices.indexOf(b)}
              onChange={(e) => setBi(Number(e.target.value))}
            />
          </label>
          <label className="storm-check">
            <input type="checkbox" checked={grouped} onChange={(e) => setGrouped(e.target.checked)} />
            What if the storm were grouped into one incident
          </label>
        </section>
        <section className="an-panel">
          <h2>Result</h2>
          <div className="stat">
            <span>servers alerting</span>
            <span>{config.alerts}</span>
          </div>
          <div className="stat">
            <span>first case</span>
            <span>{minutes(shown.firstCaseMin)}</span>
          </div>
          <div className="stat">
            <span>last case</span>
            <span className="hero">{minutes(shown.lastCaseMin)}</span>
          </div>
          <div className="stat">
            <span>set by</span>
            <span>{shown.boundBy === "collection" ? "collections" : "uplink"}</span>
          </div>
          <div className="stat">
            <span>collections sent out</span>
            <span>
              {shown.cases} ({shown.bytesOutGb.toFixed(shown.bytesOutGb < 1 ? 3 : 1)} GB)
            </span>
          </div>
        </section>
      </aside>
    </>
  );
}

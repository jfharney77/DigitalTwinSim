import { useEffect, useMemo, useState } from "react";
import { fetchLoadStep, fetchTransient } from "../api";
import { useLevel } from "../level";
import {
  aboveText,
  buildHash,
  flowTop,
  kw,
  leavesChart,
  linePath,
  parseHash,
  pumpText,
  settleText,
  ticks,
  windowFor,
  xAt,
  yAt,
  type Frame,
} from "../stepChart";
import type { LoadStepResponse, StepSummary, TransientResponse } from "../types";

const ORDER = ["hold", "pi-light", "pi-full", "feedforward", "full"] as const;
const DELAYS = [0.1, 0.5, 1, 2, 5] as const;

const W = 640;
const RISE_H = 230;
const FLOW_H = 150;
const PAD = { left: 46, right: 14, top: 12, bottom: 26 };

const ORIGIN_LABEL: Record<string, string> = {
  twin: "the twin's trace",
  table: "coolant table",
  handbook: "handbook figure",
  estimate: "estimate",
};

function Chart({
  height,
  runs,
  selected,
  tMax,
  range,
  pick,
  title,
  marks,
  stepAt,
}: {
  height: number;
  runs: TransientResponse[];
  selected: string;
  tMax: number;
  range: [number, number];
  pick: (s: { flowLpm: number; riseK: number }) => number;
  title: string;
  marks: { value: number; label: string; kind: "limit" | "target" }[];
  stepAt: number;
}) {
  const f: Frame = {
    x: PAD.left,
    y: PAD.top,
    w: W - PAD.left - PAD.right,
    h: height - PAD.top - PAD.bottom,
    tMin: 0,
    tMax,
    vMin: range[0],
    vMax: range[1],
  };
  const front = runs.find((r) => r.strategy === selected);
  return (
    <svg
      className="step-chart"
      viewBox={`0 0 ${W} ${height}`}
      role="img"
      aria-label={title}
    >
      {ticks(range[0], range[1]).map((v) => (
        <g key={v}>
          <line className="step-grid" x1={f.x} x2={f.x + f.w} y1={yAt(f, v)} y2={yAt(f, v)} />
          <text className="step-tick" x={f.x - 6} y={yAt(f, v) + 4} textAnchor="end">
            {v}
          </text>
        </g>
      ))}
      {ticks(0, tMax, 6).map((t) => (
        <text key={t} className="step-tick" x={xAt(f, t)} y={height - 8} textAnchor="middle">
          {t} s
        </text>
      ))}
      <line
        className="step-when"
        x1={xAt(f, stepAt)}
        x2={xAt(f, stepAt)}
        y1={f.y}
        y2={f.y + f.h}
      />
      {marks
        .filter((m) => m.value > range[0] && m.value < range[1])
        .map((m) => (
          <g key={m.label}>
            <line
              className={`step-mark step-mark-${m.kind}`}
              x1={f.x}
              x2={f.x + f.w}
              y1={yAt(f, m.value)}
              y2={yAt(f, m.value)}
            />
            {m.kind === "limit" && (
              <text className="step-mark-label" x={f.x + f.w - 4} y={yAt(f, m.value) - 5} textAnchor="end">
                {m.label}
              </text>
            )}
          </g>
        ))}
      {runs
        .filter((r) => r.strategy !== selected)
        .map((r) => (
          <path key={r.strategy} className="step-line" d={linePath(f, r.samples, pick)} />
        ))}
      {front && (
        <path
          className="step-line step-line-selected"
          data-selected-line={front.strategy}
          d={linePath(f, front.samples, pick)}
        />
      )}
    </svg>
  );
}

function SummaryTable({
  rows,
  names,
  selected,
  onPick,
}: {
  rows: StepSummary[];
  names: Record<string, string>;
  selected: string;
  onPick: (id: string) => void;
}) {
  return (
    <div className="step-table-wrap">
      <table className="step-table">
        <thead>
          <tr>
            <th scope="col">Strategy</th>
            <th scope="col">Peak rise</th>
            <th scope="col">Above 15 K</th>
            <th scope="col">Within 0.5 K of 10 K after</th>
            <th scope="col">Pump power before the step, of full flow</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.strategy} className={r.strategy === selected ? "is-selected" : ""}>
              <th scope="row">
                <button
                  className="step-row-pick"
                  aria-pressed={r.strategy === selected}
                  onClick={() => onPick(r.strategy)}
                >
                  {names[r.strategy] ?? r.strategy}
                </button>
              </th>
              <td>{r.peakRiseK.toFixed(2)} K</td>
              <td>{aboveText(r.secondsAboveLimit)}</td>
              <td>{settleText(r.settleSeconds)}</td>
              <td>{pumpText(r.pumpPowerOneIn)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function LoadStepPage() {
  const level = useLevel();
  const start = useMemo(() => parseHash(window.location.hash, ORDER, DELAYS), []);
  const [page, setPage] = useState<LoadStepResponse | null>(null);
  const [strategy, setStrategy] = useState(start.strategy ?? "feedforward");
  const [caseId, setCaseId] = useState(start.caseId ?? "full");
  const [delay, setDelay] = useState(start.delay ?? 1);
  const [runs, setRuns] = useState<TransientResponse[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchLoadStep()
      .then(setPage)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    let live = true;
    Promise.all(ORDER.map((s) => fetchTransient(s, delay, caseId)))
      .then((r) => live && setRuns(r))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [delay, caseId]);

  useEffect(() => {
    window.history.replaceState(null, "", `#${buildHash(strategy, caseId, delay, 1)}`);
  }, [strategy, caseId, delay]);

  // Back, forward or a pasted link while the page is open.
  useEffect(() => {
    const onHash = () => {
      const h = parseHash(window.location.hash, ORDER, DELAYS);
      if (h.strategy) setStrategy(h.strategy);
      if (h.caseId) setCaseId(h.caseId);
      if (h.delay) setDelay(h.delay);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const names = useMemo(
    () => Object.fromEntries(page?.pageCopy.strategies.map((s) => [s.id, s.name]) ?? []),
    [page],
  );
  const win = windowFor(caseId);
  const current = runs.find((r) => r.strategy === strategy) ?? null;
  const copy = page?.pageCopy.strategies.find((s) => s.id === strategy);
  const theCase = page?.cases.find((c) => c.id === caseId);
  const limit = page?.limitK ?? 15;
  const target = page?.setPointK ?? 10;
  const held = runs.find((r) => r.strategy === "hold");
  const heldLeaves = held ? leavesChart(held.samples, win.tMax, win.rise[1]) : false;
  const stepWords = theCase ? `${kw(theCase.fromWatts)} to ${kw(theCase.toWatts)}` : "";

  return (
    <>
      <div className="an-hero">
        <h2>What the pumps do when the load steps</h2>
        <p>{page?.pageCopy.intro}</p>
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        <div className="an-card">
          <div className="btnrow" role="group" aria-label="Pump strategy">
            {ORDER.map((s) => (
              <button
                key={s}
                className={s === strategy ? "primary" : ""}
                aria-pressed={s === strategy}
                onClick={() => setStrategy(s)}
              >
                {names[s] ?? s}
              </button>
            ))}
          </div>
          {current && (
            <p className="step-readout" data-step-readout={strategy}>
              <strong>{names[strategy]}.</strong> Peak rise{" "}
              {current.summary.peakRiseK.toFixed(2)} K
              {strategy === "hold" &&
                `, heading for ${current.summary.headsForK.toFixed(2)} K`}
              . Above {limit} K: {aboveText(current.summary.secondsAboveLimit)}. Within
              0.5 K of {target} K after: {settleText(current.summary.settleSeconds)}.
              (Model estimates.)
            </p>
          )}
          {runs.length > 0 && (
            <>
              <h3 className="step-chart-title">
                Coolant rise from supply to return, K ({stepWords} at 10 s)
              </h3>
              <Chart
                height={RISE_H}
                runs={runs}
                selected={strategy}
                tMax={win.tMax}
                range={win.rise}
                pick={(s) => s.riseK}
                title={
                  `Coolant rise over time for five pump strategies through a ${stepWords} step. ` +
                  runs
                    .map((r) => `${names[r.strategy] ?? r.strategy}: peak ${r.summary.peakRiseK.toFixed(2)} K`)
                    .join("; ") +
                  `. Limit ${limit} K, set point ${target} K. The table below has the same figures.`
                }
                marks={[
                  { value: limit, label: `${limit} K limit (estimate)`, kind: "limit" },
                  { value: target, label: `${target} K set point`, kind: "target" },
                ]}
                stepAt={10}
              />
              <h3 className="step-chart-title">Coolant flow, L/min</h3>
              <Chart
                height={FLOW_H}
                runs={runs}
                selected={strategy}
                tMax={win.tMax}
                range={[0, flowTop(runs, win.tMax)]}
                pick={(s) => s.flowLpm}
                title={
                  `Coolant flow over time for the same five runs. ` +
                  runs
                    .map(
                      (r) =>
                        `${names[r.strategy] ?? r.strategy}: ${r.summary.flowBeforeLpm} to ${r.summary.flowAfterLpm} L/min`,
                    )
                    .join("; ") +
                  "."
                }
                marks={[]}
                stepAt={10}
              />
              <div className="mini step-key">
                <span className="step-key-line step-key-selected" /> {names[strategy]}
                <span className="step-key-line" /> the other four
                <span className="step-key-line step-key-when" /> the load steps
                <span className="step-key-line step-key-target" /> {target} K set point
                {heldLeaves && held && (
                  <span>
                    {" "}
                    · Flow held leaves the top of the chart on its way to{" "}
                    {held.summary.headsForK.toFixed(1)} K.
                  </span>
                )}
              </div>
            </>
          )}
          {copy && <div className="poweron-desc step-note">{copy.note}</div>}
          {runs.length > 0 && (
            <SummaryTable
              rows={runs.map((r) => r.summary)}
              names={names}
              selected={strategy}
              onPick={setStrategy}
            />
          )}
          {page && (
            <div className="step-table-wrap">
              <h3 className="step-chart-title">If the estimates are wrong</h3>
              <div className="mini">
                Peak rise on the 60 to 264 kW step with one estimate changed at a
                time. Feedback tuned at 60 kW crosses {limit} K in{" "}
                {page.feedbackCrossings} of {page.sensitivity.length}, feedback tuned
                at 264 kW in {page.feedbackFullCrossings} and feedforward in{" "}
                {page.feedforwardCrossings}. The order never changes.
              </div>
              <table className="step-table step-table-gap">
                <thead>
                  <tr>
                    <th scope="col">Changed</th>
                    <th scope="col">{names["pi-light"]}</th>
                    <th scope="col">{names["pi-full"]}</th>
                    <th scope="col">{names.feedforward}</th>
                  </tr>
                </thead>
                <tbody>
                  {page.sensitivity.map((r) => (
                    <tr key={r.id}>
                      <th scope="row">{r.label}</th>
                      <td>{r.feedback.peakRiseK.toFixed(1)} K</td>
                      <td>{r.feedbackFull.peakRiseK.toFixed(1)} K</td>
                      <td>{r.feedforward.peakRiseK.toFixed(1)} K</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {page && <p className="mini step-caveat">{page.pageCopy.caveat}</p>}
        </div>
      </div>

      <aside className="controls">
        {page && (
          <section className="an-panel">
            <h2>Load step</h2>
            <div className="btnrow" role="group" aria-label="Size of the load step">
              {page.cases.map((c) => (
                <button
                  key={c.id}
                  className={c.id === caseId ? "primary" : ""}
                  aria-pressed={c.id === caseId}
                  onClick={() => setCaseId(c.id)}
                >
                  {c.name}
                </button>
              ))}
            </div>
            <div className="mini step-gap">
              The small step is where settings tuned for full load swing without
              settling.
            </div>
          </section>
        )}
        {page && (
          <section className="an-panel">
            <h2>Telemetry delay</h2>
            <div className="btnrow" role="group" aria-label="Telemetry delay in seconds">
              {page.delaysS.map((d) => (
                <button
                  key={d}
                  className={d === delay ? "primary" : ""}
                  aria-pressed={d === delay}
                  onClick={() => setDelay(d)}
                >
                  {d} s
                </button>
              ))}
            </div>
            <div className="mini step-gap">
              How late the rack's power reading reaches the pump controller. It
              changes the feedforward run only. Its peak rise on the 60 to 264
              kW step:
            </div>
            {page.delaySweep.map((r) => (
              <div className="stat" key={r.delayS}>
                <span>{r.delayS} s late</span>
                <span>
                  {r.summary.peakRiseK.toFixed(2)} K
                  {r.summary.secondsAboveLimit > 0 ? ", over the limit" : ""}
                </span>
              </div>
            ))}
          </section>
        )}
        {page && (
          <section className="an-panel">
            <h2>What the model assumes</h2>
            {page.constants.map((c) => (
              <div className="stat step-constant" key={c.id} title={c.note}>
                <span>
                  {c.label}
                  <em> ({ORIGIN_LABEL[c.origin]})</em>
                </span>
                <span className="step-value">
                  {c.value.toLocaleString("en-US")} {c.unit}
                </span>
              </div>
            ))}
            <div className="mini step-gap">
              Before the return sensor sees anything, {page.checks.pipeDeadS} s
              at 90 L/min, the rise has grown by{" "}
              {page.checks.deadTimeGrowthExactK} K. With instant telemetry the
              pump's own lag still costs up to{" "}
              {page.checks.feedforwardLagBoundK} K. The derivation is in
              spec_transient.md in the repository.
            </div>
          </section>
        )}
      </aside>
    </>
  );
}

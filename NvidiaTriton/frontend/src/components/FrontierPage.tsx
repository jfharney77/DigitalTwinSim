import { useEffect, useState } from "react";
import { fetchFrontier } from "../api";
import { useLevel } from "../level";
import { FrontierChart } from "./FrontierChart";
import type { FrontierPick, FrontierResponse } from "../types";
import "../frontier.css";

// What the batch delay buys (#frontier). The backend sweeps its own
// scheduler over generated arrivals (backend/app/frontier.py) and this page
// draws the result. It computes nothing of its own: the recommendation is a
// row of the response's `picks` table, which is the backend's recommend()
// written out for every target.

const n = (x: number, digits = 0) =>
  x.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
const ms = (us: number) => n(us / 1000, 2);

// The last row of this rate whose threshold the target reaches.
function lookup(picks: FrontierPick[], rate: number, targetUs: number): FrontierPick | null {
  let found: FrontierPick | null = null;
  for (const row of picks) {
    if (row.ratePerS === rate && row.fromP99Us <= targetUs) found = row;
  }
  return found;
}

export function FrontierPage() {
  const [data, setData] = useState<FrontierResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [modelId, setModelId] = useState<string | null>(null);
  const [rate, setRate] = useState<number | null>(null);
  const [target, setTarget] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchFrontier()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) {
    return (
      <div className="stage">
        <div className="mini an-error">{error}</div>
      </div>
    );
  }
  if (!data) return <div className="stage" />;

  const model = data.models.find((mdl) => mdl.id === modelId) ?? data.models[0];
  const theRate = rate ?? data.defaultRatePerS;
  const targetText = target ?? String(data.defaultP99TargetMs);
  const targetMs = Number(targetText);
  const targetOk = targetText.trim() !== "" && Number.isFinite(targetMs) && targetMs >= 0;
  const targetUs = targetOk ? Math.round(targetMs * 1000) : null;
  const pick = targetUs === null ? null : lookup(model.picks, theRate, targetUs);
  const rows = model.points
    .filter((p) => p.ratePerS === theRate)
    .sort((a, b) => a.delayUs - b.delayUs);
  const lowest = rows.reduce((lo, p) => Math.min(lo, p.p99Us), Infinity);

  return (
    <>
      <div className="an-hero">
        <h2>{data.title}</h2>
        <p>{data.intro}</p>
      </div>

      <div className="stage">
        <div className="an-card frontier-card">
          <div className="frontier-models" role="group" aria-label="Arrival model">
            {data.models.map((mdl) => (
              <button
                key={mdl.id}
                className={mdl.id === model.id ? "active" : ""}
                aria-pressed={mdl.id === model.id}
                onClick={() => setModelId(mdl.id)}
              >
                {mdl.name}
              </button>
            ))}
          </div>
          <p className="frontier-model-note">{model.description}</p>

          <div className="frontier-controls">
            <label className="field">
              Request rate
              <select
                className="frontier-rate"
                value={theRate}
                onChange={(e) => setRate(Number(e.target.value))}
              >
                {data.rates.map((r) => (
                  <option key={r} value={r}>
                    {n(r)} requests a second
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              p99 target, milliseconds
              <input
                className="frontier-target"
                type="number"
                inputMode="decimal"
                min={0}
                step={0.5}
                value={targetText}
                onChange={(e) => setTarget(e.target.value)}
              />
            </label>
          </div>

          <div className="frontier-pick" aria-live="polite">
            {!targetOk && <p>Enter a p99 target in milliseconds.</p>}
            {targetOk && pick && (
              <>
                <p className="frontier-pick-head">
                  Recommended delay: <strong>{n(pick.delayUs)} µs</strong>
                </p>
                <p>
                  At {n(theRate)} requests a second it spends{" "}
                  <strong>{n(pick.gpuUsPerRequest)} µs</strong> of GPU time per
                  request with a p99 of <strong>{ms(pick.p99Us)} ms</strong>.{" "}
                  {pick.delayUs === 0
                    ? "No longer delay in the sweep does better under this target."
                    : `Against delay 0 that is ${n(pick.gpuSavingPct, 1)}% less GPU time, and p99 is ${ms(Math.abs(pick.p99CostUs))} ms ${pick.p99CostUs >= 0 ? "higher" : "lower"}.`}
                </p>
              </>
            )}
            {targetOk && !pick && (
              <>
                <p className="frontier-pick-head">No delay in the sweep meets this target</p>
                <p>
                  At {n(theRate)} requests a second the lowest p99 of any
                  swept delay is <strong>{ms(lowest)} ms</strong>.
                </p>
              </>
            )}
          </div>

          <FrontierChart
            points={model.points}
            rates={data.rates}
            rate={theRate}
            pick={pick}
            targetUs={targetUs}
            modelName={model.name}
          />

          <div
            className="frontier-table-wrap"
            tabIndex={0}
            role="region"
            aria-label={`Every swept delay at ${n(theRate)} requests a second`}
          >
            <table className="frontier-table">
              <caption>
                {model.name}, {n(theRate)} requests a second, {n(data.requestsPerRun)}{" "}
                requests per run
              </caption>
              <thead>
                <tr>
                  <th scope="col">Delay (µs)</th>
                  <th scope="col">GPU µs per request</th>
                  <th scope="col">p99 (ms)</th>
                  <th scope="col">p50 (ms)</th>
                  <th scope="col">Mean batch</th>
                  <th scope="col">Served per second</th>
                  <th scope="col">Against the target</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((p) => {
                  const picked = pick !== null && pick.delayUs === p.delayUs;
                  return (
                    <tr key={p.delayUs} className={picked ? "frontier-row-pick" : ""}>
                      <th scope="row">{n(p.delayUs)}</th>
                      <td>{n(p.gpuUsPerRequest)}</td>
                      <td>{ms(p.p99Us)}</td>
                      <td>{ms(p.p50Us)}</td>
                      <td>{n(p.meanBatch, 2)}</td>
                      <td>{n(p.throughputPerS, 1)}</td>
                      <td className="frontier-verdict">
                        {targetUs === null
                          ? ""
                          : picked
                            ? "recommended"
                            : p.p99Us <= targetUs
                              ? "meets it"
                              : "over it"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="frontier-cost">{data.costNote}</p>
        </div>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>{data.explain.title}</h2>
          <p className="frontier-eq">{data.explain.equation}</p>
          <p className="an-desc">{data.explain.explanation}</p>
        </section>
        <section className="an-panel">
          <h2>What this does not capture</h2>
          <ul className="frontier-limits">
            {data.limits.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </section>
      </aside>
    </>
  );
}

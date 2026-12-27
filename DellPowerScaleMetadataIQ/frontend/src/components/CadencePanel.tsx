import { useEffect, useState } from "react";
import { fetchCadence } from "../api";
import { useLevel } from "../level";
import {
  PERIOD_STOPS,
  ageBands,
  bandText,
  budgetText,
  fleetSentence,
  gapText,
  min1,
  nearestStop,
  pct1,
  periodText,
} from "../cadence";
import type { Alignment, CadenceInputs, CadencePlan, IndexState } from "../types";

// How often to export, how stale the answer is, and what a burst does
// (DCI-328). Every number comes from backend/app/cadence.py; this file only
// formats, and cadence.ts places the bands.

const num = (x: number) => x.toLocaleString("en-US");

export function CadencePanel({
  initial,
  state,
}: {
  initial: CadencePlan;
  state: IndexState | null;
}) {
  const [plan, setPlan] = useState<CadencePlan>(initial);
  // null until a control moves: the defaults came with the trace.
  const [inputs, setInputs] = useState<CadenceInputs | null>(null);
  const [alignment, setAlignment] = useState<Alignment>("aligned");
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    if (inputs === null) {
      setPlan(initial);
      return;
    }
    let stale = false;
    fetchCadence(inputs)
      .then((p) => {
        if (stale) return;
        setPlan(p);
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [inputs, level, initial]);

  const values = inputs ?? plan.inputs;
  const set = (patch: Partial<CadenceInputs>) => setInputs({ ...values, ...patch });
  const fleet = plan.fleet.find((f) => f.id === alignment);
  const bands = ageBands(plan.clusters, fleet);
  const parts = state?.parts ?? [];
  const period = periodText(values.period);

  return (
    <div className="cadence">
      {parts.length > 0 && (
        <>
          <h3>Each cluster's part of the index at this step</h3>
          <table className="cmp-table cadence-parts">
            <thead>
              <tr>
                <th>cluster</th>
                <th>age</th>
                <th>rate × age</th>
                <th>entries that differ</th>
                <th>against rate × age</th>
                <th>export job</th>
              </tr>
            </thead>
            <tbody>
              {parts.map((p) => (
                <tr key={p.id} data-cluster={p.id} className={p.busy ? "cmp-live" : undefined}>
                  <td>{p.name}</td>
                  <td>{num(p.ageMinutes)} min</td>
                  <td>{num(p.rateTimesAgeK)} k</td>
                  <td className="cmp-ours">{num(p.uniqueK)} k</td>
                  <td>{gapText(p.rateTimesAgeK, p.uniqueK)}</td>
                  <td>
                    {p.busy ? "running" : "idle"}
                    {p.skippedTicks > 0 && `, ${p.skippedTicks} ticks skipped`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3>How often should a cluster export?</h3>
      <p className="mini">{plan.intro}</p>
      {error && <div className="mini an-error">{error}</div>}
      <div className="sizing-controls">
        <label className="field">
          <span>
            Export every: <strong>{period}</strong>
          </span>
          <input
            type="range"
            className="cadence-period"
            min={0}
            max={PERIOD_STOPS.length - 1}
            step={1}
            value={nearestStop(values.period)}
            aria-valuetext={period}
            onChange={(e) => set({ period: PERIOD_STOPS[Number(e.target.value)] })}
          />
        </label>
        <label className="field">
          <span>
            Job budget: <strong>{Math.round(values.beta * 100)}% of the time</strong>
          </span>
          <input
            type="range"
            min={5}
            max={50}
            step={5}
            value={Math.round(values.beta * 100)}
            aria-valuetext={`${Math.round(values.beta * 100)} percent`}
            onChange={(e) => set({ beta: Number(e.target.value) / 100 })}
          />
        </label>
        <label className="field">
          <span>
            Minutes of age worth the whole job share: <strong>{num(values.w)}</strong>
          </span>
          <input
            type="range"
            min={10}
            max={1000}
            step={10}
            value={values.w}
            aria-valuetext={`${values.w} minutes`}
            onChange={(e) => set({ w: Number(e.target.value) })}
          />
        </label>
        {inputs && <button onClick={() => setInputs(null)}>Back to Dell's 30 minutes</button>}
      </div>

      <div
        className="cadence-bands"
        role="img"
        aria-label={`How old each part of the index is when exporting every ${period}. ${bands
          .map((b) => `${b.label}: ${bandText(b)}`)
          .join(". ")}.`}
      >
        {bands.map((b) => (
          <div className="cadence-band-row" key={b.id} data-band={b.id}>
            <span className="cadence-band-label">{b.label}</span>
            <span className="cadence-band-track">
              <span
                className="cadence-band-fill"
                style={{ left: `${b.leftPct}%`, width: `${b.widthPct}%` }}
              />
              <span className="cadence-band-mean" style={{ left: `${b.meanPct}%` }} />
            </span>
            <span className="cadence-band-text">{bandText(b)}</span>
          </div>
        ))}
      </div>
      <p className="mini">
        Each bar runs from the youngest to the oldest that part of the index gets, and the mark is
        the average. The bottom bar is a question across all three clusters, which is as old as its
        oldest part.
      </p>

      <div className="cadence-align" role="group" aria-label="How the three schedules line up">
        {plan.fleet.map((f) => (
          <button
            key={f.id}
            aria-pressed={alignment === f.id}
            className={alignment === f.id ? "primary" : undefined}
            onClick={() => setAlignment(f.id)}
          >
            {f.label}
          </button>
        ))}
      </div>
      <p className="cadence-fleet">
        {fleetSentence(plan.fleet, alignment)} {fleet?.note}{" "}
        {plan.host.align
          ? `Aligned, ${num(plan.host.arrivingK)} thousand documents arrive together, ${pct1(plan.host.ratio)} of what the index host is assumed to take in one period, so aligning is the better choice here.`
          : `Aligned, ${num(plan.host.arrivingK)} thousand documents arrive together, ${pct1(plan.host.ratio)} of what the index host is assumed to take in one period. That is enough to weigh against aligning.`}
      </p>
      <p className="mini">{plan.fleetNote}</p>

      <table className="cmp-table cadence-clusters">
        <thead>
          <tr>
            <th>cluster</th>
            <th>one cycle</th>
            <th>entries sent</th>
            <th>of the raw changes</th>
            <th>job runs</th>
            <th>shortest period in budget</th>
            <th>period the weight picks</th>
          </tr>
        </thead>
        <tbody>
          {plan.clusters.map((c) => (
            <tr key={c.id}>
              <td>{c.name}</td>
              <td>{c.cycleMinutes.toFixed(2)} min</td>
              <td>{num(c.uniqueK)} k</td>
              <td>{pct1(c.uniqueRatio)}</td>
              <td>{budgetText(c, values.beta)}</td>
              <td className="cmp-ours">{min1(c.minPeriodMinutes)} min</td>
              <td>{min1(c.bestPeriodMinutes)} min</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        {plan.floorNote} At this budget the floor is 3 ÷ {values.beta.toFixed(2)} ={" "}
        {min1(plan.floorMinutes)} minutes. The weight's period is close to √(2 × weight × 3) ={" "}
        {min1(plan.weightClosedFormMinutes)} minutes.
      </p>

      <h3>The same change at this period</h3>
      <p className="mini">{plan.burstNote}</p>
      <table className="cmp-table cadence-burst">
        <thead>
          <tr>
            <th>if a tick finds the job busy</th>
            <th>changelist</th>
            <th>lands after</th>
            <th>oldest the part gets</th>
            <th>ticks that found it busy</th>
            <th>normal age again after</th>
          </tr>
        </thead>
        <tbody>
          {plan.burst.map((b) => (
            <tr key={b.rule} data-rule={b.rule}>
              <td>{b.label}</td>
              <td>{num(Math.round(b.changelistK))} k</td>
              <td>{min1(b.landsAt)} min</td>
              <td className="cmp-ours">{min1(b.worstAgeMinutes)} min</td>
              <td>{b.ticksMissed.length}</td>
              <td>{min1(b.recoveredAt)} min</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Just before it lands the index is missing {num(plan.burstMissingK)} thousand entries on
        that cluster. Rate × age says {num(plan.burstRateTimesAgeK)} thousand, about{" "}
        {num(Math.round(plan.burstTimesTooLow))} times too few.
      </p>

      <details className="cadence-assumptions">
        <summary>What is assumed</summary>
        <p className="mini">{plan.estimateNote}</p>
        <table className="cmp-table">
          <thead>
            <tr>
              <th>input</th>
              <th>value</th>
              <th>basis</th>
            </tr>
          </thead>
          <tbody>
            {plan.assumptions.map((a) => (
              <tr key={a.name}>
                <td>{a.name}</td>
                <td>{a.value}</td>
                <td>{a.basis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}

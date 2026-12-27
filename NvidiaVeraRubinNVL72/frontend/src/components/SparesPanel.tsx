import { useEffect, useState } from "react";
import { fetchSpares } from "../api";
import { useLevel } from "../level";
import { crossoverFor, crossoverText, percent, pickCase, sparesText, verdict } from "../spares";
import type { SparesResponse } from "../types";

// DCI-263: how many of the rack's trays to hold back as spares. Every figure
// is the backend's (app/spares.py); the three pickers only choose a case.
export function SparesPanel() {
  const level = useLevel();
  const [data, setData] = useState<SparesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rateId, setRateId] = useState<string | null>(null);
  const [hours, setHours] = useState<number | null>(null);
  const [crews, setCrews] = useState<number | null>(null);

  useEffect(() => {
    let live = true;
    fetchSpares()
      .then((d) => {
        if (live) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  if (error) return <p className="mini spares-error">Could not load the spares table: {error}</p>;
  if (!data) return null;

  const rate = rateId ?? data.defaultRateId;
  const repair = hours ?? data.defaultRepairHours;
  const crew = crews ?? data.defaultCrews;
  const chosen = pickCase(data.cases, rate, repair, crew);
  const rateInfo = data.rates.find((r) => r.id === rate);

  return (
    <section className="fault-compare spares-panel">
      <h3>{data.title}</h3>
      <p className="mini spares-lead">Every rate here is an estimate. None is NVIDIA's.</p>
      <p className="mini">{data.intro}</p>
      <div className="spares-picks">
        <label className="field">
          Tray failure rate (estimate)
          <select className="spares-rate" value={rate} onChange={(e) => setRateId(e.target.value)}>
            {data.rates.map((r) => (
              <option key={r.id} value={r.id}>
                {r.label}: one in {Math.round(r.mtbfDays)} days
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Trays in repair at once
          <select
            className="spares-crews"
            value={crew}
            onChange={(e) => setCrews(Number(e.target.value))}
          >
            {data.crewChoices.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="btnrow spares-repair" role="group" aria-label="Time to return a tray (estimate)">
        {data.repairs.map((r) => (
          <button
            key={r.hours}
            className={r.hours === repair ? "primary" : ""}
            aria-pressed={r.hours === repair}
            title={r.label}
            onClick={() => setHours(r.hours)}
          >
            {r.hours} h
          </button>
        ))}
      </div>
      <p className="mini spares-repair-label">
        Time to return a tray (estimate): {data.repairs.find((r) => r.hours === repair)?.label}.
      </p>
      {chosen && (
        <>
          <p className="spares-verdict" aria-live="polite">
            {verdict(chosen)}
          </p>
          <div className="fault-compare-scroll">
            <table className="spares-table">
              <thead>
                <tr>
                  <th scope="col">Job uses</th>
                  <th scope="col">Share of time it can run</th>
                  <th scope="col">Checkpoint every</th>
                  <th scope="col">Lost to checkpoints and restarts</th>
                  <th scope="col">Useful work, share of the rack</th>
                  <th scope="col">Result</th>
                </tr>
              </thead>
              <tbody>
                {chosen.rows.map((r) => (
                  <tr
                    key={r.traysUsed}
                    data-trays={r.traysUsed}
                    className={r.traysUsed === chosen.bestTraysUsed ? "spares-best" : undefined}
                  >
                    <th scope="row">
                      {r.traysUsed} trays, {sparesText(r.spares)}
                    </th>
                    <td>{percent(r.canRun)}</td>
                    <td>{r.tauHours.toFixed(1)} h</td>
                    <td>{percent(r.waste)}</td>
                    <td className="spares-goodput">{percent(r.goodput)}</td>
                    <td>{r.traysUsed === chosen.bestTraysUsed ? "most work done" : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mini spares-down">
            With these inputs no tray is away {percent(chosen.downShares[0], 1)} of the time, one
            is away {percent(chosen.downShares[1], 1)} and two or more{" "}
            {percent(Math.max(0, 1 - chosen.downShares[0] - chosen.downShares[1]), 1)}.
          </p>
          <p className="mini spares-crossover">
            {rateInfo ? `${rateInfo.label}, ${crew === 1 ? "one crew" : `${crew} crews`}. ` : ""}
            {crossoverText(crossoverFor(data.crossovers, rate, crew, data.trays), data.trays)}{" "}
            {crossoverText(crossoverFor(data.crossovers, rate, crew, data.trays - 1), data.trays)}
          </p>
        </>
      )}
      <p className="mini">{data.note}</p>
      <h4 className="spares-question">{data.question.prompt}</h4>
      <p className="mini">{data.question.answer}</p>
      <h4>What the table rests on</h4>
      <div className="fault-compare-scroll">
        <table className="spares-inputs">
          <thead>
            <tr>
              <th scope="col">Input</th>
              <th scope="col">Value</th>
              <th scope="col">Basis</th>
              <th scope="col">Note</th>
            </tr>
          </thead>
          <tbody>
            {data.inputs.map((i) => (
              <tr key={i.id}>
                <th scope="row">{i.label}</th>
                <td>
                  {i.value.toLocaleString("en-US", { maximumFractionDigits: 6 })} {i.unit}
                </td>
                <td>
                  {i.basis === "source"
                    ? "published"
                    : i.basis === "derived"
                      ? "estimate, from published counts for another machine"
                      : "estimate"}
                </td>
                <td>
                  {i.note}
                  {i.source && (
                    <>
                      {" "}
                      <a href={i.source.url} target="_blank" rel="noreferrer">
                        {i.source.label}
                      </a>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h4>What the model leaves out</h4>
      <ul className="mini spares-limits">
        {data.limits.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
    </section>
  );
}

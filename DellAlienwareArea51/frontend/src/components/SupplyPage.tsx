import { useEffect, useMemo, useState } from "react";
import { fetchSupply } from "../api";
import { envelopeChart, rateCell, rateText } from "../charts";
import { useLevel } from "../level";
import type { SupplyResponse } from "../types";

// DCI-333. Steady watts are the airflow page's subject. This page asks
// whether the supply shuts down on the graphics card's millisecond spikes.
// The trip point and filter are unpublished, so each filter speed is paired
// with the lowest trip point that would pass Intel's excursion test.

const BOX = { x: 46, y: 14, w: 400, h: 236 };

export function SupplyPage() {
  const [data, setData] = useState<SupplyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [optionId, setOptionId] = useState("gold-850");
  const [loadId, setLoadId] = useState("session-peak");
  const level = useLevel();

  useEffect(() => {
    fetchSupply()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  const option = data?.options.find((o) => o.id === optionId) ?? data?.options[0];
  const row = option?.loads.find((l) => l.loadId === loadId) ?? option?.loads[0];
  const load = data?.loads.find((l) => l.id === row?.loadId);
  const chart = useMemo(() => (option ? envelopeChart(option.envelope, BOX) : null), [option]);
  const peakName = data?.loads[0]?.name.toLowerCase() ?? "the session's peak step";

  return (
    <>
      <div className="an-hero">
        <h2>{data?.title ?? "Will the supply trip on a spike"}</h2>
        <p>{data?.intro ?? ""}</p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && option && row && (
          <section className="an-card supply-card">
            <div className="btnrow supply-chips" role="group" aria-label="Power supply">
              {data.options.map((o) => (
                <button
                  key={o.id}
                  className={o.id === option.id ? "primary" : ""}
                  aria-pressed={o.id === option.id}
                  onClick={() => setOptionId(o.id)}
                >
                  {o.name}
                </button>
              ))}
            </div>
            <div className="btnrow load-chips" role="group" aria-label="Load">
              {data.loads.map((l) => (
                <button
                  key={l.id}
                  className={l.id === row.loadId ? "primary" : ""}
                  aria-pressed={l.id === row.loadId}
                  onClick={() => setLoadId(l.id)}
                >
                  {l.name}, {l.dcW} W
                </button>
              ))}
            </div>
            <p className="mini supply-note">
              {option.note} {load?.note}
            </p>

            <dl className="supply-facts">
              <div>
                <dt>Load on the supply</dt>
                <dd>{row.loadPercent.toFixed(0)}% of {option.ratedW.toLocaleString("en-US")} W</dd>
              </div>
              <div>
                <dt>Trips on one spike, least forgiving settings Intel allows</dt>
                <dd data-fact="trips">
                  {row.worstTripsPerHour > 0
                    ? `${rateText(row.bestTripsPerHour)} to ${rateText(row.worstTripsPerHour)}`
                    : "none: no allowed spike reaches the trip point"}
                </dd>
              </div>
              <div>
                <dt>Holds through a mains dropout for</dt>
                <dd>
                  {row.holdUpMs.toFixed(1)} ms (Intel asks {data.holdUpRequiredMs} ms at full load;
                  capacitor estimated at {option.bulkUf} µF)
                </dd>
              </div>
              <div>
                <dt>From the wall, and lost as heat in the supply</dt>
                <dd>
                  {row.wallW.toFixed(0)} W and {row.heatW.toFixed(0)} W, at the{" "}
                  {row.efficiencyPercent.toFixed(1)}% the 80 PLUS level requires
                </dd>
              </div>
            </dl>
            <p className="an-desc">{data.lesson}</p>
          </section>
        )}

        {data && option && (
          <section className="an-card">
            <h3 className="cat-name">Trips an hour, by trip point and filter</h3>
            <p className="mini">
              {option.name} at {peakName}, {data.loads[0].dcW} W. Columns are the trip point as a
              percent of the rating; rows are how slowly the protection reacts. Greyed settings
              would shut the supply down during Intel's own excursion test, so a supply built to
              the guide cannot have them.
            </p>
            <div className="table-scroll">
              <table className="fit-table margin-map">
                <thead>
                  <tr>
                    <th>Filter</th>
                    {option.marginMap.oppPercents.map((p) => (
                      <th key={p}>{p}%</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {option.marginMap.rows.map((line, i) => (
                    <tr key={option.marginMap.filterMs[i]}>
                      <th scope="row">{option.marginMap.filterMs[i]} ms</th>
                      {line.map((cell, j) => (
                        <td
                          key={j}
                          className={cell.passesExcursionTest ? "" : "map-fails"}
                          data-pass={cell.passesExcursionTest}
                          title={
                            cell.passesExcursionTest
                              ? rateText(cell.tripsPerHour)
                              : `Fails Intel's excursion test. ${rateText(cell.tripsPerHour)}`
                          }
                        >
                          {rateCell(cell.tripsPerHour)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {row && (
              <p className="mini">
                Lowest trip point that passes Intel's test, per filter:{" "}
                {row.frontier.map((f) => `${f.filterMs} ms ${f.minOppPercent.toFixed(0)}%`).join(", ")}.
                {row.worstTripsPerHour > 0 &&
                  ` To stay under one trip in 10,000 hours with a 5 ms filter the trip point would have to be ${row.oppPercentForTarget.toFixed(0)}% of the rating.`}
              </p>
            )}
          </section>
        )}

        {data && option && chart && (
          <section className="an-card">
            <h3 className="cat-name">What one spike may reach</h3>
            <svg
              viewBox="0 0 640 300"
              role="img"
              aria-labelledby="env-title env-desc"
              className="chart"
            >
              <title id="env-title">Spike size against spike length for the {option.name}</title>
              <desc id="env-desc">
                Total output during a spike, as a percent of the supply's rating, against how long
                the spike lasts, from 50 microseconds to 200 milliseconds. A solid line falls from
                the upper left to {option.envelope.oppPercent}%: a spike above it trips the supply.
                A dashed line shows the most PCI-SIG lets the card draw.{" "}
                {chart.crosses
                  ? "The dashed line rises above the solid one, so an allowed spike can trip this supply."
                  : "The dashed line stays below the solid one, so no single allowed spike can trip this supply."}{" "}
                {option.envelope.spikes.length} sampled spikes are drawn as dots;{" "}
                {option.envelope.sampledTrips} of them trip.
              </desc>
              {chart.yTicks.map((t) => (
                <g key={t.label}>
                  <line className="chart-grid" x1={BOX.x} x2={BOX.x + BOX.w} y1={t.y} y2={t.y} />
                  <text className="chart-tick" x={t.x - 6} y={t.y + 4} textAnchor="end">{t.label}</text>
                </g>
              ))}
              {chart.xTicks.map((t) => (
                <text key={t.label} className="chart-tick" x={t.x} y={t.y + 16} textAnchor="middle">{t.label}</text>
              ))}
              <text className="chart-axis" x={BOX.x + BOX.w / 2} y={292} textAnchor="middle">
                How long the spike lasts
              </text>
              {chart.dots.map((d, i) => (
                <circle key={i} className={d.trips ? "chart-spike chart-spike-trips" : "chart-spike"} cx={d.x} cy={d.y} r={1.8} />
              ))}
              <path className="chart-card-limit" d={chart.cardLimit} />
              <path className="chart-tolerance" d={chart.tolerance} />
              {chart.intel.map((m) => (
                <g key={m.label} data-intel={m.label}>
                  <rect className="chart-intel" x={m.x - 3.5} y={m.y - 3.5} width={7} height={7} />
                  <text className="chart-label" x={m.x - 8} y={m.y + 4} textAnchor="end">{m.label}</text>
                </g>
              ))}
              <text className="chart-label" x={chart.toleranceLabel.x} y={chart.toleranceLabel.y + 4}>
                {chart.toleranceLabel.label}
              </text>
              <text className="chart-label" x={chart.cardLabel.x} y={chart.cardLabel.y + 4}>
                {chart.cardLabel.label}
              </text>
            </svg>
            <p className="mini">
              Drawn for a 5 ms filter at the lowest trip point that passes Intel's test
              ({option.envelope.oppPercent}% of the rating), at {peakName}. Squares are the
              excursions Intel's test applies; each starts from about 70% of the rating, so a
              square can sit above the line for a supply already loaded more heavily than that.
              Dots are {option.envelope.spikes.length} spikes
              drawn from the estimated statistics.{" "}
              {chart.crosses
                ? "Where the dashed line is above the solid one, a spike the card is allowed to draw would trip this supply."
                : "The dashed line never reaches the solid one: nothing the card is allowed to draw can trip this supply on its own."}
            </p>
          </section>
        )}
      </div>

      <aside className="controls">
        {data && (
          <section className="an-panel">
            <h2>What was read and what was assumed</h2>
            <dl className="assume">
              {data.assumptions.map((a) => (
                <div key={a.label}>
                  <dt>{a.label}</dt>
                  <dd>
                    {a.value}
                    <span className="mini">
                      {" "}
                      {a.url ? (
                        <a href={a.url} target="_blank" rel="noreferrer">{a.basis}</a>
                      ) : (
                        a.basis
                      )}
                    </span>
                  </dd>
                </div>
              ))}
            </dl>
            <p className="mini">{data.caveat}</p>
            <p className="mini">
              The airflow page allows {data.traceRestW} W for everything but the processor and
              card, the supply's losses included. At the 80 PLUS minimums the supply alone loses
              about that much or more at the peak, so the session's {data.traceHeatW} W is on the
              low side.
            </p>
          </section>
        )}
      </aside>
    </>
  );
}

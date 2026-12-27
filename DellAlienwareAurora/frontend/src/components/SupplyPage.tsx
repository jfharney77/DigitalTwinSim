import { useEffect, useMemo, useState } from "react";
import { fetchSupply } from "../api";
import { envelopeChart, rateCell, rateText } from "../charts";
import { useLevel } from "../level";
import type { SupplyResponse } from "../types";

// Steady watts are the budget page's subject. This page asks whether the
// supply shuts down on the graphics card's millisecond spikes. The trip point
// and filter are unpublished, so each filter speed is paired with the lowest
// trip point that would pass each column of Intel's excursion table. Two
// rates are shown: the spike estimates as drawn, and the same spikes kept
// inside PCI-SIG's ceiling on what a card may draw.

const BOX = { x: 46, y: 14, w: 400, h: 236 };

export function SupplyPage() {
  const [data, setData] = useState<SupplyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [optionId, setOptionId] = useState("platinum-500");
  const [loadId, setLoadId] = useState("both-limits");
  const level = useLevel();

  useEffect(() => {
    fetchSupply()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  const option = data?.options.find((o) => o.id === optionId) ?? data?.options[0];
  const row = option?.loads.find((l) => l.loadId === loadId) ?? option?.loads[0];
  const load = data?.loads.find((l) => l.id === row?.loadId);
  const map = option?.marginMaps.find((m) => m.loadId === row?.loadId) ?? option?.marginMaps[0];
  const env = option?.envelopes.find((e) => e.loadId === row?.loadId) ?? option?.envelopes[0];
  const chart = useMemo(() => (env ? envelopeChart(env, BOX) : null), [env]);
  const loadName = load ? `${load.name.toLowerCase()}, ${load.dcW} W` : "";

  return (
    <>
      <div className="an-hero">
        <h2>{data?.title ?? "Will the 500 W supply trip on a spike"}</h2>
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
                <dt>Trips, if no spike exceeds what PCI-SIG lets a card draw</dt>
                <dd data-fact="within-limit">
                  {row.worstWithinLimitTripsPerHour > 0
                    ? `up to ${rateText(row.worstWithinLimitTripsPerHour)}`
                    : "none, at any trip point that passes Intel's test"}
                </dd>
              </div>
              <div>
                <dt>Trips on the spike estimates as drawn, least forgiving settings Intel allows</dt>
                <dd data-fact="trips">
                  {rateText(row.bestTripsPerHour)} to {rateText(row.worstTripsPerHour)}
                </dd>
              </div>
              <div>
                <dt>Holds through a mains dropout for</dt>
                <dd>
                  {row.holdUpMs.toFixed(1)} ms (Intel asks {data.holdUpRequiredMs} ms at full load;
                  capacitor estimated at {option.bulkUf} µF). On a 390 µF capacitor:{" "}
                  {row.catalogHoldUpMs.toFixed(1)} ms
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

        {data && option && map && row && (
          <section className="an-card">
            <h3 className="cat-name">Trips an hour, by trip point and filter</h3>
            <p className="mini">
              {option.name} with {loadName}, on the spike estimates as drawn. Columns are the
              trip point as a percent of the rating; rows are how slowly the protection reacts.
              Greyed settings would shut the supply down during even the easier column of
              Intel's excursion test. Settings marked with a dot pass the easier column and
              fail the one for supplies with the 16-pin connector.
            </p>
            <div className="table-scroll">
              <table className="fit-table margin-map">
                <thead>
                  <tr>
                    <th>Filter</th>
                    {map.oppPercents.map((p) => (
                      <th key={p}>{p}%</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {map.rows.map((line, i) => (
                    <tr key={map.filterMs[i]}>
                      <th scope="row">{map.filterMs[i]} ms</th>
                      {line.map((cell, j) => (
                        <td
                          key={j}
                          className={cell.passesLowerTest ? "" : "map-fails"}
                          data-pass={cell.passesLowerTest}
                          title={
                            (cell.passesLowerTest ? "" : "Fails Intel's excursion test. ") +
                            `${rateText(cell.tripsPerHour)}; inside the card's ceiling: ${rateText(cell.withinLimitTripsPerHour)}`
                          }
                        >
                          {rateCell(cell.tripsPerHour)}
                          {cell.passesLowerTest && !cell.passesExcursionTest ? " ·" : ""}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mini">
              Lowest trip point that passes Intel's test, per filter. Supplies of 450 W or less,
              or without the 16-pin connector:{" "}
              {row.lowerFrontier.map((f) => `${f.filterMs} ms ${f.minOppPercent.toFixed(0)}%`).join(", ")}.
              Over 450 W with the connector:{" "}
              {row.frontier.map((f) => `${f.filterMs} ms ${f.minOppPercent.toFixed(0)}%`).join(", ")}.
              To stay under one trip in 10,000 hours with a 5 ms filter the trip point would
              have to be {row.oppPercentForTarget.toFixed(0)}% of the rating on the estimates as
              drawn, and {row.withinLimitOppPercentForTarget.toFixed(0)}% if no spike exceeds the
              card's ceiling.
            </p>
          </section>
        )}

        {data && option && chart && env && (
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
                the upper left to {env.oppPercent}%: a spike above it trips the supply.
                A dashed line shows the most PCI-SIG lets the card draw.{" "}
                {chart.crosses
                  ? "The dashed line rises above the solid one, so an allowed spike can trip this supply."
                  : "The dashed line stays below the solid one, so no single allowed spike can trip this supply."}{" "}
                {env.spikes.length} sampled spikes are drawn as dots; {env.sampledTrips} of them
                trip and {env.sampledOverCardLimit} are larger than the card is allowed to draw.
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
              Drawn for a 5 ms filter at the lowest trip point that passes the easier column of
              Intel's test ({env.oppPercent}% of the rating), with {loadName}. Squares are the
              excursions that column applies. Dots are {env.spikes.length} spikes drawn from the
              estimated statistics; {env.sampledTrips} of them trip.{" "}
              {chart.crosses
                ? "Where the dashed line is above the solid one, a spike the card is allowed to draw would trip this supply."
                : "The dashed line never reaches the solid one: nothing the card is allowed to draw can trip this supply on its own. The trips counted above come from the rare estimated spike that is larger than the dashed line allows."}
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
          </section>
        )}
      </aside>
    </>
  );
}

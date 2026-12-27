// Spikes and the trip curve (GET /api/spikes, DCI-273): a second view under
// the power trace with its own request. Every number is the backend's; the
// panel picks a build and draws it.
import { useEffect, useState } from "react";
import { fetchSpikes } from "../api";
import {
  CHART, X_TICKS_MS, Y_TICKS, describeCurve, formatMs, formatMultiple, envelopeSteps, linePoints,
  tripWindow, xOf, yOf,
} from "../tripCurve";
import type { SpikeBuild, SpikesResponse } from "../types";

const n = (v: number) => v.toLocaleString("en-US");
const key = (b: { psuId: string; cpuId: string; gpuId: string }) => `${b.psuId}|${b.cpuId}|${b.gpuId}`;
const shortName = (b: SpikeBuild) =>
  `${n(b.psuRatingWatts)} W, ${b.cpuName.replace("Core ", "")} + ${b.gpuName.replace(" Blackwell", "").replace(" Workstation Edition", "")}`;

function TripChart({ build }: { build: SpikeBuild }) {
  const bottom = CHART.h - CHART.bottom;
  return (
    <svg
      className="trip-chart"
      viewBox={`0 0 ${CHART.w} ${CHART.h}`}
      role="img"
      aria-label={describeCurve(shortName(build), build.columns)}
    >
      {Y_TICKS.map((v) => (
        <g key={v}>
          <line className="trip-grid" x1={CHART.left} x2={CHART.w - CHART.right} y1={yOf(v)} y2={yOf(v)} />
          <text className="fit-text" x={CHART.left - 6} y={yOf(v) + 3} fontSize={10} textAnchor="end">
            {v}×
          </text>
        </g>
      ))}
      {X_TICKS_MS.map((ms) => (
        <g key={ms}>
          <line className="fit-tick" x1={xOf(ms)} x2={xOf(ms)} y1={bottom} y2={bottom + 4} />
          <text
            className="fit-text"
            x={xOf(ms)}
            y={bottom + 15}
            fontSize={10}
            textAnchor={ms === 1000 ? "end" : "middle"}
          >
            {formatMs(ms)}
          </text>
        </g>
      ))}
      <text className="fit-text" x={(CHART.left + CHART.w - CHART.right) / 2} y={CHART.h - 4} fontSize={10} textAnchor="middle">
        how long the spike lasts
      </text>
      <polyline className="trip-line trip-envelope" points={envelopeSteps(build.columns, build.curve[build.curve.length - 1].envelopeMultiple)} />
      <polyline className="trip-line trip-card" points={linePoints(build.curve, (p) => p.cardAllowance)} />
      <polyline className="trip-line trip-protection" points={linePoints(build.curve, (p) => p.protectionMultiple)} />
      {build.columns
        .filter((c) => c.allowanceTripsProtection && c.protectionMultiple !== null)
        .map((c) => (
          <circle
            key={c.durationMs}
            className="trip-cross"
            cx={xOf(c.durationMs)}
            cy={yOf(c.protectionMultiple ?? 1)}
            r={4}
          />
        ))}
    </svg>
  );
}

export function SpikePanel({ level }: { level: number }) {
  const [data, setData] = useState<SpikesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  useEffect(() => {
    let stale = false;
    fetchSpikes()
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  // Opens on the build with the least room for a long surge.
  const tightest = data.builds.reduce((a, b) => (b.steadyMultiple < a.steadyMultiple ? b : a));
  const build = data.builds.find((b) => key(b) === chosen) ?? tightest;
  const stretch = tripWindow(build.curve);
  const sweepFor = (row: SpikesResponse["sweep"][number]) =>
    row.cells.find((c) => key(c) === key(build))?.multiples ?? [];
  const column = build.envelopeColumn;
  const minimum = data.minimumThresholds.find((m) => m.tauMs === data.tauMs);
  const failing = data.testPeaks.filter((t) => (column === "small" ? t.smallTrips : t.largeTrips));

  return (
    <section className="spike-panel">
      <h3>{data.title}</h3>
      <p className="spike-intro">{data.intro}</p>

      <div className="spike-scroll">
        <table className="fit-table spike-table">
          <caption className="mini">
            Largest multiple of the card&apos;s board power one spike may reach before the modelled
            protection trips: {data.threshold}× the rating through a {data.tauMs} ms filter, both
            estimates.
          </caption>
          <thead>
            <tr>
              <th scope="col">Build</th>
              <th scope="col">Average load</th>
              {data.durationsMs.map((d) => (
                <th scope="col" key={d}>
                  {formatMs(d)}
                </th>
              ))}
              <th scope="col">Chart</th>
            </tr>
          </thead>
          <tbody>
            {data.builds.map((b) => {
              const shown = key(b) === key(build);
              return (
                <tr key={key(b)} className={shown ? "spike-shown" : undefined}>
                  <th scope="row">{shortName(b)}</th>
                  <td>{b.loadPercent.toFixed(1)}%</td>
                  {b.columns.map((c) => (
                    <td key={c.durationMs}>{formatMultiple(c.protectionMultiple)}</td>
                  ))}
                  <td>
                    {shown ? (
                      "shown below"
                    ) : (
                      <button type="button" onClick={() => setChosen(key(b))}>
                        Show
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <figure className="spike-figure">
        <TripChart build={build} />
        <ul className="fit-key trip-key">
          <li>
            <span className="trip-key-protection" />
            trips above this line (estimate)
          </li>
          <li>
            <span className="trip-key-envelope" />
            Intel&apos;s ATX table for a {column === "small" ? "supply of 450 W or less" : "supply over 450 W"}
          </li>
          <li>
            <span className="trip-key-card" />
            what PCI Express lets a card {build.cardColumn === "total" ? "over 75 W" : "of 75 W or less"} draw
          </li>
        </ul>
        <figcaption className="mini">
          {shortName(build)}: steady load {n(build.baseWatts)} W, {n(build.marginWatts)} W under the
          modelled trip point, so a long surge may reach {formatMultiple(build.steadyMultiple)}.{" "}
          {stretch
            ? `Between about ${formatMs(Number(stretch.fromMs.toPrecision(2)))} and ${formatMs(Number(stretch.toMs.toPrecision(2)))} the card's allowance is above the trip line; the circles mark the table's columns inside that stretch.`
            : "The card's allowance stays under the trip line at every length drawn."}{" "}
          Both axes are logarithmic. A line at the top edge is off the chart.
        </figcaption>
      </figure>
      <p className="spike-finding">{build.finding}</p>

      <div className="spike-scroll">
        <table className="fit-table spike-table spike-compare">
          <caption className="mini">The same build against each reference, as multiples of the card&apos;s board power.</caption>
          <thead>
            <tr>
              <th scope="col">Reference</th>
              {data.durationsMs.map((d) => (
                <th scope="col" key={d}>
                  {formatMs(d)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">
                Modelled protection, {data.threshold}× and {data.tauMs} ms (estimate)
              </th>
              {build.columns.map((c) => (
                <td key={c.durationMs}>{formatMultiple(c.protectionMultiple)}</td>
              ))}
            </tr>
            <tr>
              <th scope="row">
                Loosest protection that rides through Intel&apos;s test, {build.passingThreshold}× and{" "}
                {data.tauMs} ms (estimate)
              </th>
              {build.passingMultiples.map((m, i) => (
                <td key={i}>{formatMultiple(m)}</td>
              ))}
            </tr>
            <tr>
              <th scope="row">
                Intel&apos;s ATX table ({build.columns.map((c) => `${c.envelopePercent}%`).join(", ")} of rating)
              </th>
              {build.columns.map((c) => (
                <td key={c.durationMs}>{formatMultiple(c.envelopeMultiple)}</td>
              ))}
            </tr>
            {build.columns[0].envelopeOtherMultiple !== null && (
              <tr>
                <th scope="row">
                  Intel&apos;s table if the supply has no 12V-2x6 connector (
                  {build.columns.map((c) => `${c.envelopeOtherPercent}%`).join(", ")})
                </th>
                {build.columns.map((c) => (
                  <td key={c.durationMs}>{formatMultiple(c.envelopeOtherMultiple)}</td>
                ))}
              </tr>
            )}
            <tr>
              <th scope="row">PCI Express allowance for the card</th>
              {build.columns.map((c) => (
                <td key={c.durationMs}>{formatMultiple(c.cardAllowance)}</td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      <p className="mini">
        A supply set to trip at {data.threshold}× through a {data.tauMs} ms filter would shut down
        during Intel&apos;s own excursion test
        {failing.length > 0 ? ` at the ${failing.map((t) => formatMs(t.durationMs)).join(" and ")} rows` : ""}: the
        filter would read up to {Math.max(...data.testPeaks.map((t) => (column === "small" ? t.smallPeak : t.largePeak))).toFixed(2)}×
        the rating. To ride through with the same filter the trip point has to be at least{" "}
        {minimum ? (column === "small" ? minimum.small : minimum.large).toFixed(2) : "?"}×. So the two estimated rows
        above bracket the answer: the first is a tight protection, the second the loosest one this test allows.
        Dell does not say how these supplies are set, or whether they are built to Intel&apos;s guide.
      </p>

      <div className="spike-scroll">
        <table className="fit-table spike-table spike-sweep">
          <caption className="mini">
            The first row again under other guesses at the protection, for {shortName(build)}.
          </caption>
          <thead>
            <tr>
              <th scope="col">Trip point</th>
              <th scope="col">Filter</th>
              {data.durationsMs.map((d) => (
                <th scope="col" key={d}>
                  {formatMs(d)}
                </th>
              ))}
              <th scope="col">Rides through Intel&apos;s test</th>
            </tr>
          </thead>
          <tbody>
            {data.sweep.map((row) => (
              <tr key={`${row.threshold}-${row.tauMs}`} className={row.isDefault ? "spike-shown" : undefined}>
                <th scope="row">{row.threshold}× rating</th>
                <td>{row.tauMs} ms</td>
                {sweepFor(row).map((m, i) => (
                  <td key={i}>{formatMultiple(m)}</td>
                ))}
                <td>{(column === "small" ? row.passesSmallTest : row.passesLargeTest) ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mini">
        How long a spike lasts before the modelled protection trips:{" "}
        {build.critical
          .map((c) => `${c.multiple}× the card, ${c.durationMs === null ? "never" : `${c.durationMs} ms`}`)
          .join("; ")}
        . A card that spikes again and again while its average stays at board power is easier on the
        supply than one long surge:{" "}
        {build.trains
          .filter((t) => t.periodMs === 2)
          .map(
            (t) =>
              `${t.multiple}× for ${formatMs(t.spikeMs)} in every ${formatMs(t.periodMs)} reads ${n(t.firstPeakWatts)} W on the first spike and ${n(t.settledPeakWatts)} W once settled (${t.settledPercentOfRating}% of the rating)`,
          )
          .join("; ")}
        .
      </p>
      <p className="mini">{data.surge.text}</p>
      <p className="mini">
        Before the supply&apos;s control loop reacts, the extra power comes from the capacitance on the 12 V
        output. If that alone carried a {n(data.droopSurplusWatts)} W surplus for {formatMs(data.droopDurationMs)},
        the output would fall by{" "}
        {data.droop
          .map(
            (d) =>
              `${d.volts.toFixed(2)} V with ${n(d.capacitanceMicrofarads)} µF${d.estimated ? " (estimate)" : " (the load Intel's guide tests with)"}`,
          )
          .join(", ")}
        . Intel&apos;s guide lets the 12 V output sit {data.droopLimitVolts.toFixed(2)} V low. This is a bound, not a
        prediction: nothing published says how fast these supplies react.
      </p>
      <p className="mini">{data.notes}</p>
      <p className="mini">
        Read from Intel&apos;s ATX Version 3 design guide, revision 2.1a:{" "}
        <a href={data.envelopeSource} target="_blank" rel="noreferrer">
          the supply excursion table
        </a>{" "}
        and{" "}
        <a href={data.cardSource} target="_blank" rel="noreferrer">
          the card excursion limits
        </a>
        .
      </p>
    </section>
  );
}

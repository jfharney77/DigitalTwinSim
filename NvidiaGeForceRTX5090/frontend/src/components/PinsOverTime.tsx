import { useEffect, useState } from "react";
import { fetchConnector } from "../api";
import { useLevel } from "../level";
import type { AgingCase, ConnectorReport, PinPath } from "../types";

const CASE_NAME: Record<AgingCase["id"], string> = {
  even: "Six equal contacts",
  "one-worn": "One worn contact",
  "reseated-badly": "Four contacts barely touching",
  "uniform-hot": "Six equal contacts in 60 °C air",
};

const WIDTH = 260;
const HEIGHT = 120;
const LEFT = 30;
const BOTTOM = 16;

const years = (t: number) => (t === 0 ? "0" : t < 0.1 ? t.toFixed(3) : t.toFixed(1));

// Pins whose lines coincide are drawn once and named together.
function groups(c: AgingCase): { pins: number[]; index: number }[] {
  const byKey = new Map<string, { pins: number[]; index: number }>();
  c.samples[0].paths.forEach((p, i) => {
    const key = c.samples.map((s) => `${s.paths[i].amps}/${s.paths[i].terminalC}`).join();
    const found = byKey.get(key);
    if (found) found.pins.push(p.pin);
    else byKey.set(key, { pins: [p.pin], index: i });
  });
  return [...byKey.values()];
}

const pinNames = (pins: number[]) =>
  pins.length === 1 ? `pin ${pins[0]}` : `pins ${pins[0]} to ${pins[pins.length - 1]}`;

function Chart({
  c,
  value,
  max,
  unit,
  label,
  rating,
}: {
  c: AgingCase;
  value: (p: PinPath) => number;
  max: number;
  unit: string;
  label: string;
  rating?: number;
}) {
  const end = c.samples[c.samples.length - 1].years;
  const x = (t: number) => LEFT + (t / end) * (WIDTH - LEFT - 6);
  const y = (v: number) => 6 + (1 - v / max) * (HEIGHT - BOTTOM - 6);
  const lines = groups(c);
  const first = c.samples[0];
  const last = c.samples[c.samples.length - 1];
  const digits = unit === "A" ? 1 : 0;
  const summary = lines
    .map(
      (g) =>
        `${pinNames(g.pins)}: ${value(first.paths[g.index]).toFixed(digits)} to ${value(last.paths[g.index]).toFixed(digits)} ${unit}`,
    )
    .join("; ");
  return (
    <figure className="pins-chart">
      <figcaption>{label}</figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`${CASE_NAME[c.id]}, ${label}. ${summary}.`}
      >
        {[0, max / 2, max].map((v) => (
          <text key={v} x={LEFT - 4} y={y(v) + 3} textAnchor="end">
            {v}
          </text>
        ))}
        <path className="pins-axis" d={`M${LEFT} ${y(max)}V${y(0)}H${WIDTH - 6}`} />
        {rating !== undefined && (
          <>
            <path className="pins-rating" d={`M${LEFT} ${y(rating)}H${WIDTH - 6}`} />
            <text x={WIDTH - 6} y={y(rating) - 3} textAnchor="end">
              rating {rating} {unit}
            </text>
          </>
        )}
        {lines.map((g, n) => (
          <polyline
            key={g.pins[0]}
            className={n === 0 ? "pins-line-first" : "pins-line-rest"}
            points={c.samples
              .map((s) => `${x(s.years)},${y(Math.min(value(s.paths[g.index]), max))}`)
              .join(" ")}
          />
        ))}
        <text x={LEFT} y={HEIGHT - 3}>
          new
        </text>
        <text x={WIDTH - 6} y={HEIGHT - 3} textAnchor="end">
          {years(end)} model years
        </text>
      </svg>
      <div className="mini">
        {lines.map((g, n) => (
          <div key={g.pins[0]}>
            <span className={n === 0 ? "pins-key-first" : "pins-key-rest"} />
            {pinNames(g.pins)}: {value(first.paths[g.index]).toFixed(digits)} to{" "}
            {value(last.paths[g.index]).toFixed(digits)} {unit}
          </div>
        ))}
      </div>
    </figure>
  );
}

// The connector's six 12 V pins as the plug wears: a small multiple of the
// four aging cases, what survives the sweep, and every assumption.
export function PinsOverTime() {
  const [report, setReport] = useState<ConnectorReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchConnector()
      .then(setReport)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!report) return null;

  return (
    <div className="an-card pins-over-time">
      <h3>{report.title}</h3>
      <p className="uc-para">{report.intro}</p>
      <p className="uc-para">{report.specNote}</p>

      {report.cases.map((c) => (
        <section key={c.id} className="pins-case">
          <h4>{CASE_NAME[c.id]}</h4>
          <p className="mini">
            Card-end contacts when new: {c.startContactsMohm.join(", ")} mΩ.{" "}
            {c.stoppedAtYear === null
              ? "Still steady at the end of the run."
              : `Runs away at ${years(c.stoppedAtYear)} model years: the model stops at 250 °C.`}
          </p>
          <div className="pins-pair">
            <Chart
              c={c}
              value={(p) => p.amps}
              max={24}
              unit="A"
              label="Current per pin"
              rating={report.pinRatingAmps}
            />
            <Chart
              c={c}
              value={(p) => p.terminalC}
              max={260}
              unit="°C"
              label="Terminal temperature"
            />
          </div>
        </section>
      ))}

      <h4>What holds when the estimates move</h4>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Result</th>
            <th>Whole range</th>
            <th>Within the {report.riseLimitK} K limit</th>
            <th>Survives</th>
          </tr>
        </thead>
        <tbody>
          {report.results.map((r) => (
            <tr key={r.id} className="fit-row">
              <td>{r.statement}</td>
              <td>
                {r.pointsHolding} of {r.points}
              </td>
              <td>
                {r.compliantHolding} of {r.compliantPoints}
              </td>
              <td className={r.survives ? "fit-yes" : "fit-no"}>
                {r.survives ? "yes" : "no"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        At the estimates used here the terminals rise {report.riseAtRatingK} K at{" "}
        {report.pinRatingAmps} A, slightly over the {report.riseLimitK} K limit.
      </p>

      <h4>Fewer paths, more current on each</h4>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Paths open</th>
            <th>Amps on each remaining wire</th>
            <th>Wire rise over 35 °C air</th>
          </tr>
        </thead>
        <tbody>
          {report.crowding.map((r) => (
            <tr key={r.pathsOpen} className="fit-row">
              <td>{r.pathsOpen}</td>
              <td>{r.ampsPerWire} A</td>
              <td className={r.wireRiseK === null ? "fit-no" : ""}>
                {r.wireRiseK === null ? "no steady temperature" : `${r.wireRiseK} K`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h4>Assumptions</h4>
      <ul className="pins-assumptions mini">
        {report.assumptions.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
    </div>
  );
}

import { useEffect, useState } from "react";
import { fetchCircuits } from "../api";
import { useLevel } from "../level";
import type { CircuitResponse, InferenceState } from "../types";

// TI-013: the supply's 1,600 W is what it delivers; a circuit is judged on
// what comes out of the wall. Limits and figures are read from
// GET /api/circuits; the only arithmetic here is the margin left once the
// current step and the other equipment on the breaker are added.

const watts = (w: number) => `${w.toLocaleString("en-US")} W`;

export function CircuitPanel({ state }: { state: InferenceState | null }) {
  const level = useLevel();
  const [data, setData] = useState<CircuitResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [other, setOther] = useState(0);
  useEffect(() => {
    fetchCircuits()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  if (error) return <div className="an-panel mini">Circuit check unavailable: {error}</div>;
  if (!data || !state) return null;
  const wall = state.wallWatts;
  return (
    <div className="an-panel circuit-panel">
      <h2>{data.title}</h2>
      <p className="mini">
        At this step the supply delivers {watts(state.powerWatts)} and takes about{" "}
        {watts(wall)} from the wall.
      </p>
      <label className="circuit-ctl">
        other equipment on the same breaker, {watts(other)}
        <input
          type="range"
          min={0}
          max={1500}
          step={50}
          value={other}
          onChange={(e) => setOther(Number(e.target.value))}
        />
      </label>
      {data.loads[0].circuits.map((c) => {
        const margin = c.continuousWatts - wall - other;
        const verdict =
          margin >= 0 ? `fits, ${watts(margin)} to spare` : `over by ${watts(-margin)}`;
        const pct = (w: number) => `${Math.min(100, (100 * w) / c.breakerWatts)}%`;
        return (
          <div key={c.id} className={`circuit-gauge${margin < 0 ? " over" : ""}`}>
            <div className="circuit-head">
              <span>{c.label}</span>
              <span className="circuit-verdict">{verdict}</span>
            </div>
            <div
              className="circuit-bar"
              role="img"
              aria-label={`${c.label}: ${watts(wall + other)} drawn, ${watts(
                c.continuousWatts,
              )} continuous limit, ${watts(c.breakerWatts)} breaker rating`}
            >
              <span className="circuit-machine" style={{ width: pct(wall) }} />
              <span
                className="circuit-other"
                style={{ left: pct(wall), width: `calc(${pct(wall + other)} - ${pct(wall)})` }}
              />
              <span className="circuit-limit" style={{ left: pct(c.continuousWatts) }} />
            </div>
            <div className="mini">
              {((wall + other) / c.volts).toFixed(1)} A; continuous limit{" "}
              {watts(c.continuousWatts)} of {watts(c.breakerWatts)}
            </div>
          </div>
        );
      })}
      <table className="circuit-table">
        <thead>
          <tr>
            <th>from the wall</th>
            {data.loads[0].circuits.map((c) => (
              <th key={c.id}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.loads.map((l) => (
            <tr key={l.id}>
              <th scope="row">
                {l.label}, {watts(l.wallWatts)}
              </th>
              {l.circuits.map((c) => (
                <td key={c.id} className={c.fits ? "" : "over"}>
                  {c.amps} A, {c.fits ? "fits" : "over"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.summary}</p>
      <p className="mini">{data.note}</p>
    </div>
  );
}

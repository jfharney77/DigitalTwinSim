// How many of these 1U workstations one rack carries (TI-021). Every number is
// the backend's; the page only picks among the cells it was sent.
import { useEffect, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchRackFit } from "../api";
import type { RackFit, RackFitResponse } from "../types";

const UNIT = 10;

function RackColumn({ fit }: { fit: RackFit }) {
  return (
    <svg
      className="rack-column"
      viewBox={`0 0 130 ${fit.rackU * UNIT + 8}`}
      role="img"
      aria-label={`A ${fit.rackU}U rack: ${fit.machines} units filled with workstations, ${fit.emptyUnits} empty.`}
    >
      <rect className="rack-frame" x={1} y={1} width={128} height={fit.rackU * UNIT + 6} rx={4} />
      {Array.from({ length: fit.rackU }, (_, i) => {
        // Racks fill from the bottom.
        const filled = fit.rackU - 1 - i < fit.machines;
        return (
          <rect
            key={i}
            className={filled ? "rack-unit filled" : "rack-unit"}
            x={8}
            y={4 + i * UNIT + 1}
            width={114}
            height={UNIT - 2}
            rx={1.5}
          />
        );
      })}
    </svg>
  );
}

export function RackPage({ level }: { level: number }) {
  const [data, setData] = useState<RackFitResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [budget, setBudget] = useState(8);
  const [share, setShare] = useState(1);
  const [feeds, setFeeds] = useState<"single" | "ab">("single");
  const [watts, setWatts] = useState<number | null>(null);
  useEffect(() => {
    fetchRackFit()
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const fit =
    data.choices.find(
      (c) =>
        c.budgetKw === budget &&
        c.shareRendering === share &&
        c.redundancy === feeds &&
        c.wattsOverride === watts,
    ) ?? data.default;
  const caption = {
    power: data.captionPower,
    space: data.captionSpace,
    both: data.captionBoth,
  }[fit.binding];

  return (
    <section className="rackfit">
      <h2>{data.title}</h2>
      <p>{data.intro}</p>
      <div className="rackfit-picks">
        <label>
          {feeds === "ab" ? "Each feed's rating" : "Rack power budget"}{" "}
          <select value={budget} onChange={(e) => setBudget(Number(e.target.value))}>
            {data.budgets.map((b) => (
              <option key={b.budgetKw} value={b.budgetKw}>
                {b.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Running the long job at once{" "}
          <select
            value={share}
            disabled={watts !== null}
            onChange={(e) => setShare(Number(e.target.value))}
          >
            {data.shares.map((s) => (
              <option key={s} value={s}>
                {Math.round(s * 100)}%
              </option>
            ))}
          </select>
        </label>
        <label>
          Power feeds{" "}
          <select value={feeds} onChange={(e) => setFeeds(e.target.value as "single" | "ab")}>
            <option value="single">One feed</option>
            <option value="ab">Two feeds, A and B</option>
          </select>
        </label>
        <label>
          Watts per machine{" "}
          <select
            value={watts ?? ""}
            onChange={(e) => setWatts(e.target.value ? Number(e.target.value) : null)}
          >
            {data.wattChoices.map((w) => (
              <option key={w ?? "model"} value={w ?? ""}>
                {w === null ? `the twin's figure (illustrative, ${data.modelWatts} W long job)` : `${w} W`}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="rackfit-body">
        <RackColumn fit={fit} />
        <div className="rackfit-text">
          <p className="rackfit-answer">
            <strong>{fit.machines} machines</strong> in {fit.rackU}U, {fit.emptyUnits} units empty.
          </p>
          <p className="rackfit-caption">{caption}</p>
          <table>
            <tbody>
              <tr>
                <th scope="row">Fit by space</th>
                <td>{fit.fitBySpace}</td>
              </tr>
              <tr>
                <th scope="row">Fit by power</th>
                <td>{fit.fitByPower}</td>
              </tr>
              <tr>
                <th scope="row">Power the rack may use</th>
                <td>{fit.usableKw} kW</td>
              </tr>
              <tr>
                <th scope="row">Draw per machine (illustrative)</th>
                <td>{fit.wattsPerMachine} W</td>
              </tr>
              <tr>
                <th scope="row">Heat to remove</th>
                <td>
                  {fit.heatKw.toFixed(2)} kW, {Math.round(fit.btuPerHour).toLocaleString("en-US")} BTU/h
                </td>
              </tr>
              <tr>
                <th scope="row">All on the long job at once</th>
                <td>{fit.allRenderingKw.toFixed(2)} kW</td>
              </tr>
              <tr>
                <th scope="row">Fit, counting supply losses (estimate)</th>
                <td>{fit.machinesAtTheWall}</td>
              </tr>
              <tr>
                <th scope="row">Left signed out overnight</th>
                <td>{fit.overnightKw.toFixed(2)} kW</td>
              </tr>
            </tbody>
          </table>
          {fit.overBudgetIfAllRender && <p className="rackfit-warning">{data.peakWarning}</p>}
          <p>{data.overnight}</p>
          {data.notes.map((n) => (
            <p key={n} className="seats-note">
              {n}
            </p>
          ))}
          <p className="seats-note">
            Phase balance and breaker curves are in the{" "}
            <a href={hostedHref("PhysicsRackPower", 5217, "")}>rack power twin</a>.
          </p>
        </div>
      </div>
    </section>
  );
}

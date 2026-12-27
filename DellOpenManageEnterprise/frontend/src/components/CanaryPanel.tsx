import { useEffect, useState } from "react";
import { fetchCanary } from "../api";
import { useLevel } from "../level";
import type { Canary, CanaryCell } from "../types";
import "./CanaryPanel.css";

// What a canary group can catch (TI-051). Every number and the example draw
// come from POST /api/canary (app/canary.py); it reads nothing from the trace
// cursor.

const pct = (p: number) => {
  if (p > 0 && p < 0.001) return "under 0.1%";
  if (p < 1 && p > 0.999) return "over 99.9%";
  return `${(100 * p).toFixed(p < 0.095 ? 1 : 0)}%`;
};

const SOAKS: [number, string][] = [
  [1 / 24, "1 hour"], [1, "1 day"], [2, "2 days"], [7, "1 week"],
  [14, "2 weeks"], [30, "30 days"], [90, "90 days"],
];
const MEANS: [number, string][] = [
  [0, "at once"], [1 / 24, "1 hour"], [1, "1 day"], [7, "1 week"],
  [21, "3 weeks"], [90, "90 days"],
];

const CELL = 22;
const LETTERS = "ABCDEFGH";

function Grid({ cells, picked, letters, label }: {
  cells: CanaryCell[];
  picked: (c: CanaryCell) => boolean;
  letters: boolean;
  label: string;
}) {
  const cols = cells.length <= 64 ? 16 : 25;
  const width = cols * CELL;
  const height = Math.ceil(cells.length / cols) * CELL;
  return (
    <svg className="canary-grid" viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={label} style={{ maxWidth: width * 1.3 }}>
      {cells.map((c, i) => {
        const x = (i % cols) * CELL;
        const y = Math.floor(i / cols) * CELL;
        return (
          <g key={i}>
            <rect x={x + 3} y={y + 3} width={CELL - 6} height={CELL - 6} rx={3}
              className={`canary-server${c.affected ? " is-affected" : ""}`} />
            {picked(c) && (
              <rect x={x + 1} y={y + 1} width={CELL - 2} height={CELL - 2} rx={5}
                className="canary-pick" />
            )}
            {letters && c.variant !== null && (
              <text x={x + CELL / 2} y={y + CELL / 2 + 3.5} textAnchor="middle"
                className="canary-letter">
                {LETTERS[c.variant]}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

const drawResult = (cells: CanaryCell[], picked: (c: CanaryCell) => boolean) =>
  cells.some((c) => c.affected && picked(c))
    ? "holds an affected server"
    : "holds no affected server";

function Choice({ label, value, options, onChange }: {
  label: string;
  value: number;
  options: [number, string][];
  onChange: (v: number) => void;
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => onChange(Number(e.target.value))}>
        {options.map(([v, text]) => (
          <option key={text} value={v}>{text}</option>
        ))}
      </select>
    </label>
  );
}

export function CanaryPanel() {
  const [fleet, setFleet] = useState(48);
  const [affected, setAffected] = useState(3);
  const [size, setSize] = useState(2);
  const [soakDays, setSoak] = useState(1);
  const [meanDaysToShow, setMean] = useState(7);
  const [variants, setVariants] = useState(3);
  const [draw, setDraw] = useState(1);
  const [data, setData] = useState<Canary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const k = Math.min(affected, fleet);
  const n = Math.min(size, fleet);

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchCanary({ fleet, affected: k, size: n, soakDays, meanDaysToShow, variants, draw, level })
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 120);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [fleet, k, n, soakDays, meanDaysToShow, variants, draw, level]);

  const slider = (text: string, value: number, min: number, max: number,
                  set: (v: number) => void) => (
    <label>
      {text}: {value}
      <input type="range" min={min} max={max} step={1} value={value}
        onChange={(e) => set(Number(e.target.value))} />
    </label>
  );

  return (
    <section className="canary-panel" aria-labelledby="canary-title">
      <h3 id="canary-title">What would a canary catch?</h3>
      {data && <p className="canary-lede">{data.soakNote}</p>}
      <div className="canary-controls">
        {slider("Servers in the fleet", fleet, 8, 200, setFleet)}
        {slider("Servers the fault hits", k, 1, Math.min(24, fleet), setAffected)}
        {slider("Canary size", n, 1, fleet, setSize)}
        <Choice label="Soak before the fleet follows" value={soakDays} options={SOAKS}
          onChange={setSoak} />
        <Choice label="Mean time for the fault to show" value={meanDaysToShow}
          options={MEANS} onChange={setMean} />
        {slider("Hardware variants", variants, 2, 8, setVariants)}
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <p className="canary-result">
            The canary catches the fault <strong>{pct(data.detection)}</strong> of
            the time: it holds an affected server {pct(data.contains)} of the time,
            and the fault shows within the soak {pct(data.shows)} of the time. With
            each server showing on its own clock: {pct(data.detectionIndependent)}.
          </p>
          <p className="canary-result">
            {data.detection >= 1
              ? "It cannot be missed with these settings."
              : `If it is missed, ${data.serversAfterCanary} more servers get the package, ${data.affectedExposedIfMissed.toFixed(1)} of them affected on average.`}
            {" "}Days added: {Number(data.daysAdded.toFixed(2))}.
          </p>
          <div className="canary-key">
            <span><i className="canary-swatch is-affected" />affected</span>
            <span><i className="canary-swatch is-picked" />in the canary</span>
            <button type="button" onClick={() => setDraw((d) => (d % 1000) + 1)}>
              Another draw
            </button>
          </div>
          <p className="canary-caption">
            Example draw {draw}: a random canary of {data.size}{" "}
            {drawResult(data.cells, (c) => c.inCanary)}.
          </p>
          <Grid cells={data.cells} picked={(c) => c.inCanary} letters={false}
            label={`${data.fleet} servers, ${data.affected} affected, ${data.size} in a random canary that ${drawResult(data.cells, (c) => c.inCanary)}`} />
          <p className="canary-note">{data.placementNote}</p>
          <table className="canary-table">
            <thead>
              <tr>
                <th>Canary size</th>
                <th>Holds an affected server</th>
                <th>Catches the fault</th>
              </tr>
            </thead>
            <tbody>
              {data.table.map((r) => (
                <tr key={r.size} data-size={r.size}>
                  <td>{r.size}{r.size === data.size ? " (chosen)" : ""}</td>
                  <td>{pct(r.contains)}</td>
                  <td>{pct(r.detection)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {data.byVariant ? (
            <>
              <h4>One server of each variant</h4>
              <p className="canary-result">
                Say the fault follows variant A. One server of each of{" "}
                {data.byVariant.variants} variants holds it{" "}
                <strong>{pct(data.byVariant.stratifiedContains)}</strong> of the time
                and catches the fault {pct(data.byVariant.stratifiedDetection)}. A
                random canary of {data.byVariant.variants} holds it{" "}
                {pct(data.byVariant.randomContains)} and catches it{" "}
                {pct(data.byVariant.randomDetection)}.
              </p>
              <Grid cells={data.cells} picked={(c) => c.inVariantCanary} letters
                label={`One server of each of ${data.byVariant.variants} variants; variant A is the affected one`} />
              <p className="canary-note">{data.variantNote}</p>
            </>
          ) : (
            <p className="canary-note">
              Too few unaffected servers to make {variants} variants.
            </p>
          )}
          <p className="canary-note">{data.timingNote}</p>
          <p className="canary-note">{data.exampleNote}</p>
          <p className="canary-note">{data.procedureNote}</p>
        </>
      )}
    </section>
  );
}

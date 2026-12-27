import { useEffect, useState } from "react";
import { fetchFaultRace } from "../api";
import {
  fmtAmps,
  fmtI2t,
  fmtJoules,
  fmtSeconds,
  interruptedPoints,
  pickCell,
  pickOpening,
  pickSpread,
  spreadSentence,
  unprotectedPoints,
  xOf,
  yOf,
} from "../breakerRace";
import type { Frame } from "../breakerRace";
import { useLevel } from "../level";
import type { BreakerRaceResponse } from "../types";

// The breaker's race (DCI-258): a section of the DC fault page. Every number
// is a field of GET /api/faultrace (backend app/breaker_race.py); the three
// rows of buttons only choose which cell and which delay to read.

const UNIT_TEXT: Record<string, string> = { uH: "µH", mOhm: "mΩ", us: "µs" };
const TAG_TEXT: Record<string, string> = {
  source: "published",
  derived: "from the twin's engine",
  estimate: "estimate",
};
const T_TICKS = [1e-6, 1e-5, 1e-4, 1e-3, 1e-2];

function Pick({
  label,
  className,
  value,
  options,
  unit,
  onChoose,
}: {
  label: string;
  className: string;
  value: number;
  options: number[];
  unit: string;
  onChoose: (v: number) => void;
}) {
  return (
    <div className={`swing-presets ${className}`} role="group" aria-label={label}>
      <span className="fault-choice-label">{label}</span>
      {options.map((o) => (
        <button
          key={o}
          className={o === value ? "active" : ""}
          aria-pressed={o === value}
          onClick={() => onChoose(o)}
        >
          {o} {unit}
        </button>
      ))}
    </div>
  );
}

export function BreakerRace() {
  const level = useLevel();
  const [data, setData] = useState<BreakerRaceResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cap, setCap] = useState<number | null>(null);
  const [loop, setLoop] = useState<number | null>(null);
  const [delay, setDelay] = useState<number | null>(null);

  useEffect(() => {
    let live = true;
    fetchFaultRace()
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

  if (error) return <div className="an-error">Could not load the breaker's race: {error}</div>;
  if (!data) return null;

  const d = data;
  const capMf = cap ?? d.defaultCapMf;
  const loopUh = loop ?? d.defaultLoopUh;
  const delayUs = delay ?? d.defaultDelayUs;
  const cell = pickCell(d.cells, capMf, loopUh);
  const open = cell && pickOpening(cell, delayUs);
  const spread = pickSpread(d.spreads, loopUh, delayUs);
  if (!cell || !open) return null;

  const mccbS = d.mccbOpenMs * 1e-3;
  const frame: Frame = {
    width: 600,
    height: 250,
    padLeft: 58,
    padRight: 14,
    padTop: 14,
    padBottom: 24,
    tMin: 1e-7,
    tMax: 4e-2,
    yMax: cell.peakAmps * 1.15,
  };
  const openS = open.openUs * 1e-6;
  const title = `Fault current with ${capMf} mF behind a ${loopUh} µH loop`;
  const described =
    `Unprotected, the current peaks at ${fmtAmps(cell.peakAmps)} after ${fmtSeconds(cell.peakUs * 1e-6)}. ` +
    `The solid-state breaker trips at ${fmtAmps(d.tripAmps)} and opens at ${fmtSeconds(openS)} carrying ${fmtAmps(open.openAmps)}. ` +
    `The moulded-case breaker opens at ${fmtSeconds(mccbS)}, after the discharge is over.`;

  return (
    <section className="race">
      <h3>{d.title}</h3>
      <p className="race-lead">Every circuit value and breaker timing in this section is an estimate.</p>
      <p className="swing-summary">{d.intro}</p>

      <Pick
        className="race-cap"
        label="Bus capacitance"
        value={capMf}
        options={d.capChoicesMf}
        unit="mF"
        onChoose={setCap}
      />
      <Pick
        className="race-loop"
        label="Loop inductance"
        value={loopUh}
        options={d.loopChoicesUh}
        unit="µH"
        onChoose={setLoop}
      />
      <Pick
        className="race-delay"
        label="Trip to open"
        value={delayUs}
        options={d.delayChoicesUs}
        unit="µs"
        onChoose={setDelay}
      />

      <div className="swing-stats">
        <div className="stat">
          <span>current climbs at</span>
          <span className="race-slope">{cell.slopeAmpsPerUs.toFixed(0)} A/µs</span>
        </div>
        <div className="stat">
          <span>unprotected peak</span>
          <span className="race-peak">
            {fmtAmps(cell.peakAmps)} at {fmtSeconds(cell.peakUs * 1e-6)}
          </span>
        </div>
        <div className="stat">
          <span>stored in the capacitors</span>
          <span>{fmtJoules(cell.storedJoules)}</span>
        </div>
        <div className="stat">
          <span>solid-state breaker opens at</span>
          <span>{fmtSeconds(openS)}</span>
        </div>
        <div className="stat">
          <span>carrying</span>
          <span className="race-open-amps">{fmtAmps(open.openAmps)}</span>
        </div>
        <div className="stat">
          <span>in the loop's inductance then</span>
          <span className="race-inductor">{fmtJoules(open.inductorJoules)}</span>
        </div>
        <div className="stat">
          <span>let through by then, I²t</span>
          <span>{fmtI2t(open.letThrough)}</span>
        </div>
        <div className="stat">
          <span>moulded-case breaker at {d.mccbOpenMs} ms lets out</span>
          <span className="race-mccb">{fmtJoules(cell.mccb.energyJoules)}</span>
        </div>
      </div>

      <figure className="swing-chart race-chart">
        <figcaption className="swing-chart-title">{title}</figcaption>
        <svg viewBox={`0 0 ${frame.width} ${frame.height}`} role="img" aria-label={`${title}. ${described}`}>
          <rect
            x={0.5} y={0.5} width={frame.width - 1} height={frame.height - 1} rx={4}
            fill="var(--die)" stroke="var(--line)"
          />
          {[0, frame.yMax / 2, frame.yMax].map((v) => (
            <g key={v}>
              <line
                x1={frame.padLeft} x2={frame.width - frame.padRight}
                y1={yOf(v, frame)} y2={yOf(v, frame)} stroke="var(--line)"
              />
              <text
                x={frame.padLeft - 6} y={yOf(v, frame) + 3.5} textAnchor="end"
                fontSize={10} fill="var(--txt-dim)"
              >
                {v === 0 ? "0" : fmtAmps(v)}
              </text>
            </g>
          ))}
          {T_TICKS.map((t) => (
            <g key={t}>
              <line
                x1={xOf(t, frame)} x2={xOf(t, frame)} y1={frame.padTop}
                y2={frame.height - frame.padBottom} stroke="var(--line)"
              />
              <text
                x={xOf(t, frame)} y={frame.height - 7} textAnchor="middle"
                fontSize={10} fill="var(--txt-dim)"
              >
                {fmtSeconds(t)}
              </text>
            </g>
          ))}
          <polyline
            className="race-line-unprotected" fill="none" stroke="var(--txt-dim)"
            strokeWidth={1.6} strokeDasharray="5 3" strokeLinejoin="round"
            points={unprotectedPoints(cell.samples, frame)}
          />
          <g className="race-trip">
            <line
              x1={frame.padLeft} x2={frame.width - frame.padRight}
              y1={yOf(d.tripAmps, frame)} y2={yOf(d.tripAmps, frame)}
              stroke="var(--code-txt)" strokeDasharray="2 3"
            />
            <text
              x={xOf(mccbS, frame) - 8} y={yOf(d.tripAmps, frame) - 4}
              textAnchor="end" fontSize={10} fill="var(--txt)"
            >
              trip {fmtAmps(d.tripAmps)}
            </text>
          </g>
          <polyline
            className="race-line-sscb" fill="none" stroke="var(--accent)" strokeWidth={2.2}
            strokeLinejoin="round" points={interruptedPoints(cell.samples, open, frame)}
          />
          <g className="race-open">
            <circle cx={xOf(openS, frame)} cy={yOf(open.openAmps, frame)} r={5} fill="var(--map-focus)" />
            <text
              x={frame.padLeft + 6} y={yOf(open.openAmps, frame) - 12}
              fontSize={10} fill="var(--txt)"
            >
              opens {fmtSeconds(openS)}, {fmtAmps(open.openAmps)}
            </text>
          </g>
          <g className="race-mccb-mark">
            <line
              x1={xOf(mccbS, frame)} x2={xOf(mccbS, frame)} y1={frame.padTop}
              y2={frame.height - frame.padBottom} stroke="var(--core-hot)" strokeDasharray="2 3"
            />
            <text
              x={xOf(mccbS, frame) - 5} y={frame.padTop + 11} textAnchor="end"
              fontSize={10} fill="var(--txt)"
            >
              moulded-case opens {fmtSeconds(mccbS)}
            </text>
          </g>
        </svg>
        <ul className="swing-key">
          <li>
            <span className="swing-swatch dashed" style={{ ["--swatch" as string]: "var(--txt-dim)" }} aria-hidden="true" />
            unprotected discharge
          </li>
          <li>
            <span className="swing-swatch" style={{ ["--swatch" as string]: "var(--accent)" }} aria-hidden="true" />
            with the solid-state breaker
          </li>
        </ul>
      </figure>
      <p className="mini">{d.caption}</p>

      <p className="swing-summary race-lesson">{d.lesson}</p>
      {spread && <p className="mini race-spread">{spreadSentence(spread, d.capChoicesMf)}</p>}

      <h4>Where the energy is</h4>
      <table className="cmp race-ledger">
        <thead>
          <tr>
            <th>when</th>
            <th>capacitors have given up</th>
            <th>held in the inductance</th>
            <th>turned to heat in the loop</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>solid-state breaker opens, {fmtSeconds(openS)}</td>
            <td>
              {fmtJoules(open.capReleasedJoules)} of {fmtJoules(cell.storedJoules)}
            </td>
            <td>{fmtJoules(open.inductorJoules)}</td>
            <td>{open.resistorJoules.toFixed(2)} J</td>
          </tr>
          <tr>
            <td>moulded-case breaker opens, {fmtSeconds(mccbS)}</td>
            <td>
              {fmtJoules(cell.mccb.energyJoules)} of {fmtJoules(cell.storedJoules)}
            </td>
            <td>0 J</td>
            <td>
              {fmtJoules(cell.mccb.energyJoules)}, {fmtI2t(cell.mccb.capLetThrough)}, plus up to{" "}
              {fmtI2t(cell.mccb.rectifierLetThrough)} from the rectifier
            </td>
          </tr>
        </tbody>
      </table>

      <h4>The same loop at {d.lowVoltage.volts} V</h4>
      <p className="swing-summary race-low">{d.lowVoltageNote}</p>

      <h4>The circuit used higher up this page</h4>
      <p className="swing-summary race-page-circuit">{d.pageCircuitNote}</p>

      <h4>The values used in this section</h4>
      <table className="cmp fault-constants race-inputs">
        <thead>
          <tr>
            <th>input</th>
            <th>value</th>
            <th>basis</th>
          </tr>
        </thead>
        <tbody>
          {d.inputs.map((i) => (
            <tr key={i.id}>
              <td>{i.label}</td>
              <td>
                {i.value.toLocaleString("en-US")} {UNIT_TEXT[i.unit] ?? i.unit}
              </td>
              <td>
                {TAG_TEXT[i.tag]}. {i.note}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="swing-provenance">
        {d.provenance.map((p) => (
          <section key={p.basis} className={`an-panel fault-basis-${p.basis}`}>
            <h4>{p.title}</h4>
            <p className="mini">{p.text}</p>
          </section>
        ))}
      </div>

      <h4>What this section leaves out</h4>
      <ul className="swing-limits mini">
        {d.limits.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
    </section>
  );
}

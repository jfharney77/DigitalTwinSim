import { useEffect, useState } from "react";
import { fetchBiometrics } from "../api";
import { fallbackRate, impostorAccept, logPos, oneIn, perDay, pinGuess, stackRows } from "../biometrics";
import { useLevel } from "../level";
import type { BiometricsResponse } from "../types";

// DCI-290: how often the match says yes to the wrong finger, and no to the
// right one. Limits, defaults, prose and sources come from GET
// /api/biometrics; the sliders redo the sums in ../biometrics.

const W = 820;
const H = 190;
const L = 14;
// Room for a label to the right of a mark at the far end of the axis.
const R = 215;
const LO = -6.5; // log10 of the left end of the axis
const HI = -2;
const AXIS_Y = 132;
const DECADES = [-6, -5, -4, -3, -2];

const pct = (v: number) => `${Number((v * 100).toFixed(2))} %`;

export function PolicyPage() {
  const level = useLevel();
  const [data, setData] = useState<BiometricsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sensorId, setSensorId] = useState<string | null>(null);
  const [fingers, setFingers] = useState<number | null>(null);
  const [tries, setTries] = useState<number | null>(null);
  const [rates, setRates] = useState<{ good: number; bad: number; day: number } | null>(null);

  useEffect(() => {
    fetchBiometrics()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const sensor = data.sensors.find((s) => s.id === (sensorId ?? data.defaultSensor)) ?? data.sensors[0];
  const m = fingers ?? data.defaultFingers;
  const k = tries ?? data.defaultTries;
  const stranger = impostorAccept(sensor.farLimit, m, k);
  const pin4 = pinGuess(4, k);
  const pin6 = pinGuess(6, k);
  const versus = stranger / pin4;

  const clustered = data.fleet.find((f) => f.id === "clustered")!;
  const flat = data.fleet.find((f) => f.id === "flat")!;
  const r = rates ?? { good: clustered.frrGood, bad: clustered.frrBad, day: clustered.badDay };
  const day = fallbackRate(data.users, data.signinsPerDay, k, r.good, r.bad, r.day);
  const ceiling = fallbackRate(data.users, data.signinsPerDay, k, flat.frrGood, flat.frrBad, flat.badDay);

  const x = (p: number) => L + logPos(p, LO, HI) * (W - L - R);
  const marks = [
    { id: "stranger", p: stranger, label: `A stranger's finger: ${oneIn(stranger)}` },
    { id: "pin4", p: pin4, label: `Four-digit PIN: ${oneIn(pin4)}` },
    { id: "pin6", p: pin6, label: `Six-digit PIN: ${oneIn(pin6)}` },
  ];
  const rows = stackRows(marks.map((mk) => x(mk.p)));
  const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
  const nTries = plural(k, "try", "tries");

  return (
    <>
      <div className="an-hero">
        <h2>Fingers and tries</h2>
        <p>{data.finding}</p>
      </div>

      <div className="stage">
        <section className="an-card retire-card policy-card" aria-labelledby="policy-odds">
          <h3 id="policy-odds">A stranger's odds</h3>
          <p className="policy-read">
            {sensor.label} reader, {plural(m, "finger", "fingers")} enrolled, {nTries}:{" "}
            <strong>{oneIn(stranger)}</strong>.{" "}
            {versus >= 1.05
              ? `That is ${versus.toFixed(1)} times as easy as guessing a random four-digit PIN in the same ${nTries}.`
              : versus <= 0.95
                ? `Guessing a random four-digit PIN in the same ${nTries} is ${(1 / versus).toFixed(1)} times as easy.`
                : `That is level with guessing a random four-digit PIN in the same ${nTries}.`}
          </p>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            role="img"
            aria-label={`Odds on a log scale. ${marks.map((mk) => mk.label).join(". ")}.`}
          >
            <rect className="policy-bar" x={L} y={AXIS_Y - 16} width={Math.max(2, x(stranger) - L)} height={12} />
            <line className="policy-axis" x1={L} x2={W - R} y1={AXIS_Y} y2={AXIS_Y} />
            {DECADES.map((d) => (
              <g key={d}>
                <line className="policy-axis" x1={x(10 ** d)} x2={x(10 ** d)} y1={AXIS_Y} y2={AXIS_Y + 5} />
                <text className="policy-tick" x={x(10 ** d)} y={AXIS_Y + 18} textAnchor="middle">
                  {oneIn(10 ** d)}
                </text>
              </g>
            ))}
            <text className="policy-tick" x={L} y={H - 8}>
              harder to get in
            </text>
            <text className="policy-tick" x={W - R} y={H - 8} textAnchor="end">
              easier to get in
            </text>
            {marks.map((mk, i) => {
              const at = x(mk.p);
              const y = AXIS_Y - 30 - rows[i] * 20;
              return (
                <g key={mk.id}>
                  <line className={`policy-mark policy-${mk.id}`} x1={at} x2={at} y1={y - 4} y2={AXIS_Y} />
                  <text className="policy-label" x={at + 6} y={y + 4}>
                    {mk.label}
                  </text>
                </g>
              );
            })}
          </svg>
          <p>{data.floor}</p>
          <table className="ledger-table policy-table">
            <thead>
              <tr>
                <th>Reader class, at Microsoft's limit</th>
                <th>Fingers</th>
                <th>Tries</th>
                <th>A stranger gets in</th>
              </tr>
            </thead>
            <tbody>
              {data.impostor.map((row) => (
                <tr key={`${row.sensor}-${row.fingers}-${row.tries}`}>
                  <td>{data.sensors.find((s) => s.id === row.sensor)?.label}</td>
                  <td>{row.fingers}</td>
                  <td>{row.tries}</td>
                  <td>{oneIn(row.probability)}</td>
                </tr>
              ))}
              {data.pins.map((p) => (
                <tr key={p.digits}>
                  <td>Random {p.digits}-digit PIN, for comparison</td>
                  <td></td>
                  <td>{p.tries}</td>
                  <td>{oneIn(p.probability)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h4>How many tries there really are</h4>
          <p>{data.lockout}</p>
        </section>

        <section className="an-card retire-card policy-fleet" aria-labelledby="policy-fleet">
          <h3 id="policy-fleet">
            A day for {data.users.toLocaleString("en-US")} people signing in {data.signinsPerDay} times
          </h3>
          <p>{data.fleetNote}</p>
          <table className="ledger-table policy-table">
            <thead>
              <tr>
                <th>Reject rates</th>
                <th>Average</th>
                <th>First touch refused</th>
                <th>PIN fallbacks a day</th>
                <th>If spread evenly</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>{flat.label}</td>
                <td>{pct(ceiling.averageFrr)}</td>
                <td>{perDay(ceiling.firstTryFailures)}</td>
                <td>{perDay(ceiling.fallbacksClustered)}</td>
                <td>{perDay(ceiling.fallbacksIndependent)}</td>
              </tr>
              <tr className="policy-yours">
                <td>
                  {pct(r.day)} of finger-days bad at {pct(r.bad)}, the rest at {pct(r.good)} (estimates)
                </td>
                <td>{pct(day.averageFrr)}</td>
                <td>{perDay(day.firstTryFailures)}</td>
                <td>
                  <strong>{perDay(day.fallbacksClustered)}</strong>
                </td>
                <td>{perDay(day.fallbacksIndependent)}</td>
              </tr>
            </tbody>
          </table>
          <p className="mini">
            With {nTries} allowed, bad finger-days give{" "}
            {day.ratio >= 10 ? Math.round(day.ratio).toLocaleString("en-US") : day.ratio.toFixed(1)} times the fallbacks
            that the same average reject rate would give if it were spread evenly.
          </p>
        </section>

        <section className="an-card retire-card an-sources">
          <h3>Sources</h3>
          {data.sources.map((s) => (
            <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
              {s.label}: {s.supports}
            </a>
          ))}
        </section>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>Policy</h2>
          <label className="field">
            Reader class
            <select aria-label="Reader class" value={sensor.id} onChange={(e) => setSensorId(e.target.value)}>
              {data.sensors.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}: false accepts under {pct(s.farLimit)}
                </option>
              ))}
            </select>
          </label>
          <p className="mini">{sensor.label}: {sensor.definition}.</p>
          <label className="field">
            Fingers enrolled: {m}
            <input
              type="range"
              aria-label="Fingers enrolled"
              min={1}
              max={data.maxFingers}
              value={m}
              onChange={(e) => setFingers(Number(e.target.value))}
            />
          </label>
          <label className="field">
            Tries before the PIN is asked for: {k}
            <input
              type="range"
              aria-label="Tries before lockout"
              min={1}
              max={data.maxTries}
              value={k}
              onChange={(e) => setTries(Number(e.target.value))}
            />
          </label>
          <div className="stat">
            <span>a stranger gets in</span>
            <span className="policy-odds">{oneIn(stranger)}</span>
          </div>
          <div className="stat">
            <span>four-digit PIN, same tries</span>
            <span>{oneIn(pin4)}</span>
          </div>
        </section>
        <section className="an-panel">
          <h2>Bad finger-days</h2>
          <label className="field">
            Finger-days that are bad: {pct(r.day)}
            <input
              type="range"
              aria-label="Share of bad finger-days"
              min={0}
              max={0.2}
              step={0.01}
              value={r.day}
              onChange={(e) => setRates({ ...r, day: Number(e.target.value) })}
            />
          </label>
          <label className="field">
            Reject rate on a bad day: {pct(r.bad)}
            <input
              type="range"
              aria-label="Reject rate on a bad day"
              min={0.1}
              max={0.9}
              step={0.05}
              value={r.bad}
              onChange={(e) => setRates({ ...r, bad: Number(e.target.value) })}
            />
          </label>
          <label className="field">
            Reject rate on a normal day: {pct(r.good)}
            <input
              type="range"
              aria-label="Reject rate on a normal day"
              min={0.01}
              max={0.1}
              step={0.01}
              value={r.good}
              onChange={(e) => setRates({ ...r, good: Number(e.target.value) })}
            />
          </label>
          <div className="stat">
            <span>PIN fallbacks a day</span>
            <span className="policy-fallbacks">{perDay(day.fallbacksClustered)}</span>
          </div>
          <div className="mini">All three rates are estimates. Microsoft's limit is an effective reject rate under 10 %.</div>
          {(rates || sensorId || fingers !== null || tries !== null) && (
            <div className="btnrow">
              <button
                onClick={() => {
                  setRates(null);
                  setSensorId(null);
                  setFingers(null);
                  setTries(null);
                }}
              >
                Back to the opening policy
              </button>
            </div>
          )}
        </section>
      </aside>
    </>
  );
}

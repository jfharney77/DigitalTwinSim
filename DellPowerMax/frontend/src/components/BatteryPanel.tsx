import { useState } from "react";
import type { SpsStudy, SweepRow } from "../types";

const ageLabel = (y: number) => (y === 0 ? "new" : `${y} y`);
const gb = (v: number) => `${Math.round(v).toLocaleString("en-US")} GB`;
const chance = (p: number) => {
  const [m, e] = p.toExponential(1).split("e");
  return (
    <>
      {m} × 10<sup>{Number(e)}</sup>
    </>
  );
};

const PLOT = { w: 640, h: 300, left: 58, right: 12, top: 12, bottom: 42 };
const COLOUR: Record<number, string> = {
  25: "var(--dell-blue)",
  35: "var(--dell-error)",
};

/** Safe write-pending limit against battery age: the model (solid) and
 * "energy divided by power" (dashed), with the chosen fixed limit across. */
function SweepPlot({
  rows,
  temps,
  limitGb,
  ageYears,
  cabinetC,
}: {
  rows: SweepRow[];
  temps: number[];
  limitGb: number;
  ageYears: number;
  cabinetC: number;
}) {
  const maxAge = Math.max(...rows.map((r) => r.ageYears));
  const top = Math.ceil(Math.max(...rows.map((r) => r.naiveLimitGb)) / 500) * 500;
  const x = (age: number) =>
    PLOT.left + (age / maxAge) * (PLOT.w - PLOT.left - PLOT.right);
  const y = (v: number) =>
    PLOT.top + (1 - v / top) * (PLOT.h - PLOT.top - PLOT.bottom);
  const line = (temp: number, key: "limitGb" | "naiveLimitGb") =>
    rows
      .filter((r) => r.cabinetC === temp)
      .map((r) => `${x(r.ageYears)},${y(r[key])}`)
      .join(" ");
  const chosen = rows.find((r) => r.ageYears === ageYears && r.cabinetC === cabinetC);
  return (
    <svg
      className="sps-plot"
      viewBox={`0 0 ${PLOT.w} ${PLOT.h}`}
      role="img"
      aria-label="Safe write-pending limit in gigabytes against battery age in years"
    >
      {Array.from({ length: top / 500 + 1 }, (_, i) => i * 500).map((v) => (
        <text key={v} x={PLOT.left - 8} y={y(v) + 4} textAnchor="end">
          {v.toLocaleString("en-US")}
        </text>
      ))}
      {Array.from({ length: maxAge + 1 }, (_, i) => i).map((a) => (
        <text key={a} x={x(a)} y={PLOT.h - 24} textAnchor="middle">
          {a}
        </text>
      ))}
      <text x={(PLOT.left + PLOT.w) / 2} y={PLOT.h - 6} textAnchor="middle">
        battery age, years
      </text>
      <text
        x={14}
        y={(PLOT.h - PLOT.bottom) / 2}
        textAnchor="middle"
        transform={`rotate(-90 14 ${(PLOT.h - PLOT.bottom) / 2})`}
      >
        limit, GB per director
      </text>
      <line
        x1={PLOT.left}
        x2={PLOT.w - PLOT.right}
        y1={y(limitGb)}
        y2={y(limitGb)}
        stroke="var(--dell-muted)"
        strokeWidth={1.5}
        strokeDasharray="2 4"
      />
      {temps.map((t) => (
        <g key={t} fill="none" stroke={COLOUR[t]} strokeWidth={2.5}>
          <polyline points={line(t, "limitGb")} />
          <polyline points={line(t, "naiveLimitGb")} strokeDasharray="7 5" strokeWidth={1.5} />
        </g>
      ))}
      {chosen && (
        <circle cx={x(chosen.ageYears)} cy={y(chosen.limitGb)} r={5} fill={COLOUR[cabinetC]} />
      )}
    </svg>
  );
}

export function BatteryPanel({
  study,
  ages,
  temps,
  ageYears,
  cabinetC,
  onChoose,
}: {
  study: SpsStudy;
  ages: number[];
  temps: number[];
  ageYears: number;
  cabinetC: number;
  onChoose: (ageYears: number, cabinetC: number) => void;
}) {
  const [limitGb, setLimitGb] = useState(512);
  const row = (age: number, temp: number) =>
    study.sweep.find((r) => r.ageYears === age && r.cabinetC === temp);
  const chosen = row(ageYears, cabinetC);
  const limits = [...new Set(study.replaceBy.map((r) => r.limitGb))];
  const sweepAges = [...new Set(study.sweep.map((r) => r.ageYears))];
  const naiveCases = [
    [0, 25],
    [5, 25],
    [3, 35],
    [5, 35],
  ];
  return (
    <div className="an-card sps-panel">
      <h2>How much can the vault battery still save?</h2>
      <p>{study.intro}</p>
      <p>{study.caveat}</p>

      <div className="uc-tabs" role="group" aria-label="Battery age">
        {ages.map((a) => (
          <button key={a} className={a === ageYears ? "active" : ""} onClick={() => onChoose(a, cabinetC)}>
            {ageLabel(a)}
          </button>
        ))}
      </div>
      <div className="uc-tabs" role="group" aria-label="Cabinet air temperature">
        {temps.map((t) => (
          <button key={t} className={t === cabinetC ? "active" : ""} onClick={() => onChoose(ageYears, t)}>
            {t} °C cabinet air
          </button>
        ))}
      </div>
      {chosen && (
        <div className="sps-readout">
          <div className="stat">
            <span>runtime to voltage cut-off</span>
            <span>{Math.round(chosen.runtimeS)} s</span>
          </div>
          <div className="stat">
            <span>charge stranded</span>
            <span>{Math.round(100 * chosen.strandedSoc)}%</span>
          </div>
          <div className="stat">
            <span>write-pending limit per director</span>
            <span className="sps-limit">{gb(chosen.limitGb)}</span>
          </div>
        </div>
      )}

      <h3>Limit against age</h3>
      <SweepPlot rows={study.sweep} temps={temps} limitGb={limitGb} ageYears={ageYears} cabinetC={cabinetC} />
      <p className="sps-key">
        Blue is 25 °C, red is 35 °C. Solid is the model, long dashes are energy
        divided by power, and the dotted line is a fixed {limitGb} GB limit.
      </p>

      <h3>Runtime and safe limit by age</h3>
      <table className="sps-table sps-sweep">
        <thead>
          <tr>
            <th>age</th>
            {temps.flatMap((t) => [
              <th key={`r${t}`}>{t} °C runtime</th>,
              <th key={`s${t}`}>stranded</th>,
              <th key={`l${t}`}>limit</th>,
            ])}
          </tr>
        </thead>
        <tbody>
          {sweepAges.map((a) => (
            <tr key={a}>
              <td>{ageLabel(a)}</td>
              {temps.flatMap((t) => {
                const r = row(a, t)!;
                return [
                  <td key={`r${t}`}>{r.runtimeS.toFixed(0)} s</td>,
                  <td key={`s${t}`}>{(100 * r.strandedSoc).toFixed(0)}%</td>,
                  <td key={`l${t}`}>{gb(r.limitGb)}</td>,
                ];
              })}
            </tr>
          ))}
        </tbody>
      </table>

      <h3>What energy divided by power would have said</h3>
      <table className="sps-table">
        <thead>
          <tr>
            <th>battery</th>
            <th>naive runtime</th>
            <th>model runtime</th>
            <th>naive limit</th>
            <th>model limit</th>
          </tr>
        </thead>
        <tbody>
          {naiveCases.map(([a, t]) => {
            const r = row(a, t)!;
            return (
              <tr key={`${a}-${t}`}>
                <td>
                  {ageLabel(a)}, {t} °C
                </td>
                <td>{r.naiveRuntimeS.toFixed(0)} s</td>
                <td>{r.runtimeS.toFixed(0)} s</td>
                <td>{gb(r.naiveLimitGb)}</td>
                <td>{gb(r.limitGb)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <div className="sps-replace">
        <h3>Replace by</h3>
        <p>{study.replaceNote}</p>
        <div className="uc-tabs" role="group" aria-label="Fixed write-pending limit">
          {limits.map((l) => (
            <button key={l} className={l === limitGb ? "active" : ""} onClick={() => setLimitGb(l)}>
              {l} GB
            </button>
          ))}
        </div>
        <table className="sps-table">
          <thead>
            <tr>
              <th>cabinet air</th>
              <th>a fixed {limitGb} GB limit stops being safe at</th>
            </tr>
          </thead>
          <tbody>
            {study.replaceBy
              .filter((r) => r.limitGb === limitGb)
              .map((r) => (
                <tr key={r.cabinetC}>
                  <td>{r.cabinetC} °C</td>
                  <td>
                    {r.years === null
                      ? "more than 60 years"
                      : r.years === 0
                        ? "already unsafe when new"
                        : `${r.years.toFixed(1)} years`}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      <h3>What the mirror protects</h3>
      <p>{study.mirrorNote}</p>
      <table className="sps-table">
        <thead>
          <tr>
            <th>how closely the two batteries' errors move together</th>
            <th>chance both flushes fail, per power loss</th>
          </tr>
        </thead>
        <tbody>
          {study.pairLoss.map((p) => (
            <tr key={p.rho}>
              <td>{p.rho === 0 ? "independent" : `correlation ${p.rho}`}</td>
              <td>{chance(p.probability)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        One flush alone fails with probability {chance(study.singleFlushProbability)} if the
        self-test error is a share of the reading, or{" "}
        {chance(study.singleFlushProbabilityOtherConvention)} if it is a share of the true
        runtime. The table uses the first, the more cautious.
      </p>

      <h3>What is assumed and what Dell states</h3>
      <p>{study.limitNote}</p>
      {study.assumptions.map((a) => (
        <div className="stat" key={a.label}>
          <span>{a.label} (estimate)</span>
          <span>{a.value}</span>
        </div>
      ))}
      <ul>
        {study.dellStates.map((d) => (
          <li key={d}>{d}</li>
        ))}
      </ul>
      <div className="an-sources">
        {study.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </div>
    </div>
  );
}

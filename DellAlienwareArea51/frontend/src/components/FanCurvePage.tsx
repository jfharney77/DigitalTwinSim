import { useEffect, useMemo, useState } from "react";
import { fetchFanCurves } from "../api";
import { fanChart } from "../charts";
import { useLevel } from "../level";
import type { CaseBalance, FanCurveResponse } from "../types";

// DCI-309. The airflow page gives each fan a fixed flow. This page solves the
// same case with a fan curve per bank and a filter that fills, and sets the
// two answers side by side. Every fan and filter figure is an estimate.

const BOX = { x: 168, y: 16, w: 420, h: 236 };
const LAYOUT_NAME: Record<string, string> = {
  "as-built": "As built",
  "add-rear-fan": "Rear fan added",
  flipped: "Top and bottom flipped",
};
const SPEED_NAME: Record<number, string> = {
  100: "Full speed",
  60: "60%, the session's peak",
  30: "30%",
};

const banksText = (b: CaseBalance) =>
  b.banks.map((x) => `${Math.round(x.cfm)}${x.direction === "out" ? " out" : ""}`).join(" / ");

export function FanCurvePage() {
  const [data, setData] = useState<FanCurveResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [speed, setSpeed] = useState(100);
  const level = useLevel();

  useEffect(() => {
    fetchFanCurves()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  const chart = useMemo(() => (data ? fanChart(data.curves, data.ventCurve, BOX) : null), [data]);
  const rows = data?.asBuilt.filter((r) => r.speedPercent === speed) ?? [];
  const today = data?.today.find((t) => t.speedPercent === speed);
  const clean = data?.asBuilt.find((r) => r.speedPercent === 100 && r.loading === 1);
  const worst = data?.asBuilt.find((r) => r.speedPercent === 100 && r.loading === 10);

  return (
    <>
      <div className="an-hero">
        <h2>{data?.title ?? "What the fans can push"}</h2>
        <p>{data?.intro ?? ""}</p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && chart && (
          <section className="an-card fan-curves">
            <h3 className="cat-name">Where the fans and the vents meet</h3>
            <svg
              viewBox="0 0 640 300"
              role="img"
              aria-labelledby="fan-chart-title fan-chart-desc"
              className="chart"
            >
              <title id="fan-chart-title">Airflow against case pressure at full speed</title>
              <desc id="fan-chart-desc">
                Five falling lines show how much air the seven intake fans deliver as case
                pressure rises, one line per filter state. One rising line shows what the rear
                openings pass at each pressure. Each crossing is where the case settles:{" "}
                {data.curves
                  .map((c) => `${c.loadingName} ${Math.round(c.operating.cfm)} CFM at ${c.operating.pressurePa.toFixed(1)} Pa`)
                  .join("; ")}
                .
              </desc>
              {chart.yTicks.map((t) => (
                <g key={t.label}>
                  <line className="chart-grid" x1={BOX.x} x2={BOX.x + BOX.w} y1={t.y} y2={t.y} />
                  <text className="chart-tick" x={t.x + 6} y={t.y + 4}>
                    {t.label}
                    {Number(t.label) === chart.maxCfm ? " CFM" : ""}
                  </text>
                </g>
              ))}
              {chart.xTicks.map((t) => (
                <text key={t.label} className="chart-tick" x={t.x} y={t.y + 16} textAnchor="middle">{t.label}</text>
              ))}
              <text className="chart-axis" x={BOX.x + BOX.w / 2} y={292} textAnchor="middle">
                Case pressure above the room, Pa
              </text>
              <path className="chart-vent" d={chart.vent.d} />
              <text className="chart-label" x={chart.vent.label.x - 4} y={chart.vent.label.y} textAnchor="end">
                {chart.vent.label.label}
              </text>
              {chart.curves.map((c) => (
                <g key={c.loading} data-loading={c.loading}>
                  <path className={`chart-fan chart-fan-${c.loading}`} d={c.d} />
                  <circle className="chart-dot" cx={c.dot.x} cy={c.dot.y} r={3.5} />
                  <text className="chart-label" x={c.label.x} y={c.label.y + 4} textAnchor="end">{c.label.label}</text>
                </g>
              ))}
            </svg>
            <p className="mini">
              Each falling line is all seven fans at full speed for one filter state; a dirtier
              filter draws a fainter line. The dots are where the case settles. Estimates
              throughout.
            </p>
            <p className="an-desc fan-lesson">{data.lesson}</p>

            <div className="btnrow speed-chips" role="group" aria-label="Fan speed">
              {data.today.map((t) => (
                <button
                  key={t.speedPercent}
                  className={t.speedPercent === speed ? "primary" : ""}
                  aria-pressed={t.speedPercent === speed}
                  onClick={() => setSpeed(t.speedPercent)}
                >
                  {SPEED_NAME[t.speedPercent] ?? `${t.speedPercent}%`}
                </button>
              ))}
            </div>
            <div className="table-scroll">
              <table className="fit-table fan-table">
                <thead>
                  <tr>
                    <th>Filters</th>
                    <th>Air in, CFM</th>
                    <th>Front / bottom / top</th>
                    <th>Case pressure, Pa</th>
                    <th>Exhaust rise at {data.heatW} W, K</th>
                  </tr>
                </thead>
                <tbody>
                  {today && (
                    <tr data-row="today">
                      <td>The airflow page (fixed flows)</td>
                      <td>{today.intakeCfm}</td>
                      <td>–</td>
                      <td>{today.pressurePa.toFixed(1)}</td>
                      <td>{today.exhaustRiseK.toFixed(1)}</td>
                    </tr>
                  )}
                  {rows.map((r) => (
                    <tr key={r.loading} data-loading={r.loading}>
                      <td>{r.loadingName}</td>
                      <td>{Math.round(r.fanInCfm)}</td>
                      <td>{banksText(r)}</td>
                      <td>{r.pressurePa.toFixed(2)}</td>
                      <td>{r.exhaustRiseK.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {clean && worst && (
              <p className="mini">
                At full speed, clean to heavily loaded: {Math.round(clean.fanInCfm)} to{" "}
                {Math.round(worst.fanInCfm)} CFM, and the exhaust rise goes from{" "}
                {clean.exhaustRiseK.toFixed(1)} to {worst.exhaustRiseK.toFixed(1)} K while the case
                is still {worst.pressurePa.toFixed(1)} Pa above the room.
              </p>
            )}
          </section>
        )}

        {data && (
          <section className="an-card">
            <h3 className="cat-name">The other fan layouts, at full speed</h3>
            <div className="table-scroll">
              <table className="fit-table layout-curve-table">
                <thead>
                  <tr>
                    <th>Layout</th>
                    <th>Filters</th>
                    <th>Fans in / out, CFM</th>
                    <th>Case pressure, Pa</th>
                    <th>Unfiltered air in, CFM</th>
                    <th>Exhaust rise, K</th>
                  </tr>
                </thead>
                <tbody>
                  {data.layouts
                    .filter((r) => r.loading === 1 || r.loading === 6)
                    .map((r) => (
                      <tr key={`${r.layout}-${r.loading}`} data-layout={r.layout}>
                        <td>{LAYOUT_NAME[r.layout] ?? r.layout}</td>
                        <td>{r.loadingName}</td>
                        <td>
                          {Math.round(r.fanInCfm)} / {Math.round(r.fanOutCfm)}
                        </td>
                        <td>{r.pressurePa.toFixed(2)}</td>
                        <td>{Math.round(r.unfilteredInCfm)}</td>
                        <td>{r.exhaustRiseK.toFixed(1)}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
            <p className="mini">
              With the top and bottom fans turned round the case goes below room pressure and air
              comes in through the gaps without crossing a filter. That layout is not one Dell
              builds.
            </p>
          </section>
        )}
      </div>

      <aside className="controls">
        {data && (
          <section className="an-panel">
            <h2>What was assumed</h2>
            <dl className="assume">
              {data.assumptions.map((a) => (
                <div key={a.label}>
                  <dt>{a.label}</dt>
                  <dd>
                    {a.value}
                    <span className="mini"> {a.basis}</span>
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

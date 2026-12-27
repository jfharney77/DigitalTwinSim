import { useEffect, useState } from "react";
import { fetchPackLife } from "../api";
import { useLevel } from "../level";
import {
  CHART_BOX,
  SERIES_DASH,
  YEAR_TICKS,
  cell,
  describeChart,
  formatYears,
  learnPeriod,
  policiesOf,
  polyline,
  seriesPoints,
  seriesSlot,
  tempsOf,
  xOf,
  yOf,
  years2,
} from "../packLife";
import type { PackCell, PackLifeResponse, PackLifeRow } from "../types";

// DCI-363: how long the energy pack keeps write-back on, by pack temperature
// and charge policy. Every figure is the backend's (app/pack.py); nothing is
// computed here.

function LifeTable({ rows, caption }: { rows: PackLifeRow[]; caption: string }) {
  const temps = tempsOf(rows);
  const policies = policiesOf(rows);
  return (
    <table className="pack-table">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Pack</th>
          {policies.map((p) => (
            <th scope="col" key={p}>
              {cell(rows, p, temps[0])?.policyLabel ?? p}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {temps.map((t) => (
          <tr key={t}>
            <th scope="row">{t} °C</th>
            {policies.map((p) => {
              const r = cell(rows, p, t);
              return <td key={p}>{r ? formatYears(r) : ""}</td>;
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const CELL_ROWS: { key: keyof PackCell; label: string; unit: string; digits: number }[] = [
  { key: "cellsInSeries", label: "Cells in series", unit: "", digits: 0 },
  { key: "c0F", label: "Capacitance, new", unit: "F a cell", digits: 0 },
  { key: "esr0Mohm", label: "Resistance, new", unit: "mΩ a cell", digits: 0 },
  { key: "vRated", label: "Rated voltage", unit: "V a cell", digits: 1 },
  { key: "vMinStack", label: "Converter cut-off", unit: "V", digits: 1 },
  { key: "efficiency", label: "Converter efficiency", unit: "", digits: 2 },
  { key: "saveWatts", label: "Save power", unit: "W", digits: 0 },
  { key: "refTempC", label: "Reference temperature", unit: "°C", digits: 0 },
  { key: "tauEolH", label: "Rated life at the reference", unit: "h", digits: 0 },
  { key: "tempDoublingC", label: "Temperature step that doubles ageing", unit: "°C", digits: 2 },
  { key: "voltDoublingV", label: "Voltage step that doubles ageing", unit: "V a cell", digits: 2 },
  { key: "fadeAtEol", label: "Capacitance lost at rated life", unit: "", digits: 2 },
  { key: "esrGrowthAtEol", label: "Resistance gained at rated life", unit: "× new", digits: 1 },
];

function CellTable({ pack }: { pack: PackCell }) {
  return (
    <table className="pack-table pack-constants">
      <caption>{pack.label}</caption>
      <tbody>
        {CELL_ROWS.map((row) => (
          <tr key={row.key}>
            <th scope="row">{row.label}</th>
            <td>
              {(pack[row.key] as number).toLocaleString("en-US", {
                minimumFractionDigits: row.digits,
                maximumFractionDigits: row.digits,
              })}
              {row.unit ? ` ${row.unit}` : ""}
            </td>
            <td className="pack-basis">{pack.basis[row.key]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function PackLifePanel() {
  const [data, setData] = useState<PackLifeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchPackLife()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const box = CHART_BOX;
  const temps = tempsOf(data.rows);
  const policies = policiesOf(data.rows);
  const pct = (g: number) => `${Math.round(g * 100)}%`;

  return (
    <div className="an-card pack-life" data-policies={policies.length}>
      <h3>{data.title}</h3>
      <p className="uc-para">{data.intro}</p>

      <svg
        className="tw-viz pack-chart"
        viewBox={`0 0 ${box.width} ${box.height}`}
        role="img"
        aria-label={describeChart(data.rows)}
      >
        {YEAR_TICKS.map((y) => (
          <g key={y}>
            <line
              className="pack-grid"
              x1={box.left}
              x2={box.width - box.right}
              y1={yOf(y)}
              y2={yOf(y)}
            />
            <text className="pack-tick" x={box.left - 8} y={yOf(y) + 4} textAnchor="end">
              {y}
            </text>
          </g>
        ))}
        {temps.map((t) => (
          <text
            className="pack-tick"
            key={t}
            x={xOf(t, temps)}
            y={box.height - box.bottom + 18}
            textAnchor="middle"
          >
            {t} °C
          </text>
        ))}
        <text className="pack-axis" x={box.left} y={box.height - 4}>
          Pack temperature
        </text>
        <text className="pack-axis" x={4} y={11}>
          Years of write-back (log scale)
        </text>
        {policies.map((p, i) => {
          const pts = seriesPoints(data.rows, p);
          const slot = seriesSlot(i);
          return (
            <g key={p} className={`pack-series pack-series-${slot + 1}`} data-policy={p}>
              <polyline points={polyline(pts)} strokeDasharray={SERIES_DASH[slot]} />
              {pts.map((pt) => (
                <circle key={pt.row.packC} cx={pt.x} cy={pt.y} r={3.5}>
                  <title>
                    {pt.row.policyLabel}, {pt.row.packC} °C: {formatYears(pt.row)} years
                  </title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <ul className="tw-viz pack-legend">
        {policies.map((p, i) => {
          const slot = seriesSlot(i);
          const row = cell(data.rows, p, temps[0]);
          return (
            <li key={p} className={`pack-series-${slot + 1}`}>
              <svg viewBox="0 0 34 8" aria-hidden="true">
                <line x1={1} x2={33} y1={4} y2={4} strokeDasharray={SERIES_DASH[slot]} />
              </svg>
              {row?.policyLabel ?? p}
              {p === "just-enough" ? ` (${pct(data.guard)} guard)` : ""}
            </li>
          );
        })}
      </ul>

      <LifeTable
        rows={data.rows}
        caption={`Estimated years of write-back, reference pack, learn cycle ${learnPeriod(data.learnDays)}`}
      />

      <p className="mini">
        A new pack at full charge delivers {data.twinCheck.modelNewJ.toFixed(0)} J to the save;
        the least charge that covers the {data.armJ.toFixed(0)} J arm line plus{" "}
        {pct(data.guard)} is {data.leastChargeNewV.toFixed(2)} V a cell. On just enough at{" "}
        {data.twinCheck.packC} °C the charge is{" "}
        {data.trajectory
          .filter((a) => [1, 5, 10].includes(Math.round(a.years)) && a.writeBack)
          .map((a) => `${a.chargeVPerCell.toFixed(2)} V after ${Math.round(a.years)}`)
          .join(", ")}{" "}
        years, and reaches the rated {data.cell.vRated.toFixed(1)} V when write-back ends.
      </p>

      <table className="pack-table">
        <caption>
          Guard on the arm line, just enough at {data.twinCheck.packC} °C. Best fixed voltage
          with no guard: {data.bestFixed.chargeVPerCell.toFixed(2)} V,{" "}
          {years2(data.bestFixed.years)} years
        </caption>
        <thead>
          <tr>
            <th scope="col">Guard</th>
            <th scope="col">Charge when new</th>
            <th scope="col">Years</th>
            <th scope="col">Against best fixed</th>
          </tr>
        </thead>
        <tbody>
          {data.guardRows.map((g) => (
            <tr key={g.guard}>
              <th scope="row">{pct(g.guard)}</th>
              <td>{g.leastChargeNewV.toFixed(2)} V</td>
              <td>{years2(g.yearsOfWriteBack)}</td>
              <td>{g.beatsBestFixed ? "longer" : "shorter"}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <table className="pack-table">
        <caption>
          Replacement date from the first {data.forecasts[0]?.measuredYears} years of learn
          cycles, {data.twinCheck.packC} °C
        </caption>
        <thead>
          <tr>
            <th scope="col">Pack</th>
            <th scope="col">Model's date</th>
            <th scope="col">Fitted date</th>
            <th scope="col">What happened</th>
          </tr>
        </thead>
        <tbody>
          {data.forecasts.map((f) => (
            <tr key={f.id}>
              <th scope="row">{f.label}</th>
              <td>{years2(f.nameplateYears)} years</td>
              <td>{years2(f.fittedYears)} years</td>
              <td>{years2(f.actualYears)} years</td>
            </tr>
          ))}
        </tbody>
      </table>

      <LifeTable
        rows={data.alternative.rows}
        caption={`${data.alternative.cell.label} (${data.horizonYears}+ means still on at the end of the calendar)`}
      />
      <p className="mini">{data.alternative.note}</p>

      {data.notes.map((n, i) => (
        <p className="uc-para pack-note" key={i}>
          {n}
        </p>
      ))}

      <details className="pack-details">
        <summary>Constants and where each comes from</summary>
        <table className="pack-table pack-constants">
          <caption>The calendar</caption>
          <tbody>
            <tr>
              <th scope="row">Learn cycle</th>
              <td>{learnPeriod(data.learnDays)}</td>
              <td className="pack-basis">{data.policyBasis.learnDays}</td>
            </tr>
            <tr>
              <th scope="row">Guard on the arm line</th>
              <td>{pct(data.guard)}</td>
              <td className="pack-basis">{data.policyBasis.guard}</td>
            </tr>
            <tr>
              <th scope="row">Calendar ends at</th>
              <td>{data.horizonYears} years</td>
              <td className="pack-basis">{data.policyBasis.horizonYears}</td>
            </tr>
          </tbody>
        </table>
        <CellTable pack={data.cell} />
        <CellTable pack={data.alternative.cell} />
      </details>
      <p className="mini">{data.basis}</p>
    </div>
  );
}

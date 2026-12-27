import { useEffect, useState } from "react";
import { fetchThermal } from "../api";
import type { ThermalResponse } from "../types";
import { fanText, fleetText, headline, liquidText, rowAt, speedText } from "../thermalChart";

// DCI-158: how hot the 64 optics run on the air-cooled Z9964F-ON and what
// the fan wall pays, by inlet temperature and airflow direction. Every
// number is the backend's GET /api/thermal.

export function ThermalPanel() {
  const [data, setData] = useState<ThermalResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tIn, setTIn] = useState(27);
  useEffect(() => {
    fetchThermal()
      .then((d) => {
        setData(d);
        setTIn(d.typicalInletC);
      })
      .catch((e) => setError(String(e)));
  }, []);
  if (error) return <p className="mini">{error}</p>;
  if (!data) return null;
  const temps = data.rows.map((r) => r.tIn);
  const row = rowAt(data, tIn) ?? data.rows[0];
  return (
    <section className="th-panel" data-inlet={row.tIn}>
      <h3>Which way the switch faces decides what its fans pay</h3>
      <label className="th-slider">
        Inlet air{" "}
        <input
          type="range"
          min={temps[0]}
          max={temps[temps.length - 1]}
          step={1}
          value={row.tIn}
          onChange={(e) => setTIn(Number(e.target.value))}
          aria-valuetext={`${row.tIn} °C`}
        />{" "}
        <span className="th-inlet">{row.tIn} °C</span>
      </label>
      <p className="th-lead">{headline(data, row)}</p>
      <div className="th-cols">
        <div className="th-col" data-orientation="intake">
          <h4>Ports face the cold aisle</h4>
          <p>{fanText(row.intakeFanW, data.intakeCeilingC)}</p>
          <p className="mini">
            {speedText(row.intakeSpeed)} · optics breathe inlet air · works to{" "}
            {data.intakeCeilingC} °C
          </p>
        </div>
        <div className="th-col" data-orientation="exhaust">
          <h4>Ports face the hot aisle</h4>
          <p>{fanText(row.exhaustFanW, data.exhaustCeilingC)}</p>
          <p className="mini">
            {speedText(row.exhaustSpeed)}
            {row.exhaustPreheatK !== null && ` · optics breathe air ${row.exhaustPreheatK} K warmer`}{" "}
            · works to {data.exhaustCeilingC} °C
          </p>
        </div>
        <div className="th-col" data-orientation="liquid">
          <h4>Z9964FL-ON, liquid cooled</h4>
          <p>0 W of fans</p>
          <p className="mini">{liquidText(data, row)}</p>
        </div>
      </div>
      <p className="th-lead">{fleetText(data)}</p>
      <details className="th-inputs">
        <summary>The model's inputs, and which are estimates</summary>
        <table>
          <tbody>
            {data.inputs.map((i) => (
              <tr key={i.id} className={i.estimated ? "th-est" : undefined}>
                <td>{i.label}</td>
                <td>
                  {i.value.toLocaleString("en-US")} {i.unit}
                </td>
                <td>{i.estimated ? `Estimate: ${i.source.replace(/^estimate:?\s*/, "")}` : i.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <p className="mini th-note">{data.note}</p>
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchLimits } from "../api";
import type { BuildLimit, LimitsResponse } from "../types";

const ALTITUDES = [0, 1500, 3000];
const CPUS = [
  { value: 185, label: "185 W" },
  { value: 225, label: "225 W" },
  { value: 330, label: "330 W" },
  { value: 350, label: "350 W (8470Q, 6458Q)" },
];
const DIMMS = [
  { value: "std", label: "below 96 GB" },
  { value: "96-2dpc", label: "96 GB, two per channel" },
  { value: "96-1dpc", label: "96 GB, one per channel" },
];

function verdictText(verdict: string, limitC: number | null): string {
  if (verdict === "liquid") return "liquid cooling only";
  if (verdict === "not-supported") return "not supported";
  if (verdict === "not-listed") return "not listed";
  return limitC === null ? verdict : `up to ${limitC} °C`;
}

function cell(row: BuildLimit, classId: string): string {
  const c = row.classes.find((x) => x.classId === classId);
  return c ? verdictText(c.verdict, c.limitC) : "—";
}

function Choice<T extends string | number>({
  label, value, options, onChange,
}: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <div className="choice">
      <span className="mini">{label}</span>
      <div className="uc-tabs">
        {options.map((o) => (
          <button key={o.value} className={o.value === value ? "active" : ""} onClick={() => onChange(o.value)}>
            {o.label}
          </button>
        ))}
      </div>
    </div>
  );
}

/** How warm the room may be, per build, from Dell's tables. */
export function LimitsPage() {
  const [altitude, setAltitude] = useState(0);
  const [cpu, setCpu] = useState(225);
  const [dimm, setDimm] = useState("std");
  const [data, setData] = useState<LimitsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchLimits(altitude, cpu, dimm)
      .then((d) => live && setData(d))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [altitude, cpu, dimm]);

  return (
    <>
      <div className="an-hero">
        <h2>How warm may the room be</h2>
        <p>
          The highest inlet temperature Dell's tables allow each build, at the
          three ASHRAE classes A2, A3 and A4.
        </p>
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        <div className="an-card limits-choices">
          <Choice label="Processors" value={cpu} options={CPUS} onChange={setCpu} />
          <Choice label="Memory modules" value={dimm} options={DIMMS} onChange={setDimm} />
          <Choice
            label="Altitude"
            value={altitude}
            options={ALTITUDES.map((a) => ({ value: a, label: `${a} m` }))}
            onChange={setAltitude}
          />
        </div>
        {data && (
          <div className="an-card limits-table">
            <table>
              <thead>
                <tr>
                  <th>Build</th>
                  <th>Highest room</th>
                  <th>A2</th>
                  <th>A3</th>
                  <th>A4</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.buildId}>
                    <td>{r.label}</td>
                    <td className="limits-ceiling">
                      {r.ceilingC === null ? verdictText(r.classes[0].verdict, null) : `${r.ceilingC} °C (${r.ceilingClass})`}
                    </td>
                    <td>{cell(r, "A2")}</td>
                    <td>{cell(r, "A3")}</td>
                    <td>{cell(r, "A4")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <aside className="controls">
        {data && (
          <section className="an-panel">
            <h2>What was read</h2>
            <p className="an-desc">{data.source}.</p>
            {data.notes.map((n) => (
              <p className="an-desc" key={n}>{n}</p>
            ))}
          </section>
        )}
      </aside>
    </>
  );
}

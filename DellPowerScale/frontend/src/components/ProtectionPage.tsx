import { useEffect, useState } from "react";
import { fetchProtection } from "../api";
import { useLevel } from "../level";
import { DurabilitySection } from "./DurabilitySection";
import { FileSizeSection } from "./FileSizeSection";
import type { ProtectionQuery, ProtectionResponse, ProtectionRow } from "../types";

// The protection explorer (DCI-008). Every figure is the twin's model,
// rounded to one significant figure: the inputs are estimates, and three
// significant figures would claim a precision nobody has.

const DEFAULT: ProtectionQuery = {
  nodes: 6,
  drivesPerNode: 20,
  driveTb: 5,
  fillPct: 57,
  nodeAfrPct: 2,
  reprotectMbpsPerDrive: 5,
};

function oneFigure(x: number): number {
  if (x === 0 || !Number.isFinite(x)) return x;
  const p = Math.pow(10, Math.floor(Math.log10(Math.abs(x))));
  return Math.round(x / p) * p;
}

export function years(y: number | null): string {
  if (y === null) return "–";
  if (!Number.isFinite(y) || y >= 1e9) return "over a billion years";
  if (y < 1) return `about ${oneFigure(y * 12)} months`;
  const r = oneFigure(y);
  if (r >= 1e6) return `about ${r / 1e6} million years`;
  return `about ${r.toLocaleString("en-US")} year${r === 1 ? "" : "s"}`;
}

export function odds(p: number | null): string {
  if (p === null) return "–";
  if (p < 1e-6) return "under 0.0001%";
  const pct = oneFigure(p * 100);
  return `${pct.toLocaleString("en-US", { maximumSignificantDigits: 1 })}%`;
}

const SLIDERS: {
  key: Exclude<keyof ProtectionQuery, "fileKib" | "policy" | "mix">;
  label: string;
  min: number;
  max: number;
  step: number;
  unit: string;
}[] = [
  { key: "nodes", label: "Nodes in the pool", min: 3, max: 40, step: 1, unit: "" },
  { key: "drivesPerNode", label: "Drives per node", min: 1, max: 60, step: 1, unit: "" },
  { key: "driveTb", label: "Drive size", min: 1, max: 32, step: 1, unit: " TB" },
  { key: "fillPct", label: "How full", min: 5, max: 100, step: 1, unit: "%" },
  { key: "nodeAfrPct", label: "Nodes lost per year (estimate)", min: 0, max: 10, step: 0.5, unit: "%" },
  {
    key: "reprotectMbpsPerDrive",
    label: "Reprotect speed per drive (estimate)",
    min: 1,
    max: 50,
    step: 1,
    unit: " MB/s",
  },
];

function same(a: ProtectionQuery, b: ProtectionQuery): boolean {
  return SLIDERS.every((s) => a[s.key] === b[s.key]);
}

function Row({ r }: { r: ProtectionRow }) {
  return (
    <tr className={`pr-row${r.default ? " pr-default" : ""}`} data-policy={r.id}>
      <td className="pr-policy">
        {r.label}
        {r.default && <div className="mini">Dell's default</div>}
      </td>
      <td>{r.tolerates}</td>
      <td className="pr-num">
        {r.dataUnits}+{r.parityUnits}
        <div className="mini">{Math.round(r.efficiencyPct)}% usable</div>
      </td>
      {r.supported ? (
        <>
          <td className="pr-num">
            {years(r.mttdlYears)}
            <div className="mini">to {years(r.mttdlYearsNoUre)} with no unreadable sectors</div>
          </td>
          <td
            className="pr-num pr-odds"
            data-odds-ok={String(Number.isFinite(r.pLossOneYear ?? Number.NaN))}
          >
            {odds(r.pLossOneYear)}
          </td>
          <td className="pr-num">
            {odds(r.pLossFiveYears)}
            <div className="mini">{odds(r.pLossFiveYearsNoUre)} with no unreadable sectors</div>
          </td>
          <td className="pr-why">{r.dominantText}</td>
        </>
      ) : (
        <td colSpan={4} className="pr-why">
          Not on this pool: {r.whyNot}
        </td>
      )}
    </tr>
  );
}

export function ProtectionPage() {
  const level = useLevel();
  const [query, setQuery] = useState<ProtectionQuery>(DEFAULT);
  const [data, setData] = useState<ProtectionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchProtection(same(query, DEFAULT) ? null : query)
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 200);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [query, level]);

  return (
    <div className="protection-page">
      <div className="an-hero">
        <h2>What each protection policy buys</h2>
        <p>{data?.intro ?? ""}</p>
      </div>
      <div className="an-card pr-card">
        {error && <div className="mini an-error">{error}</div>}
        <div className="pr-controls">
          {SLIDERS.map((s) => (
            <label key={s.key} className="pr-slider">
              <span>
                {s.label}: <strong>{query[s.key]}{s.unit}</strong>
              </span>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={query[s.key]}
                aria-label={s.label}
                onChange={(e) =>
                  setQuery((q) => ({ ...q, [s.key]: Number(e.target.value) }))
                }
              />
            </label>
          ))}
          <button className="pr-reset" onClick={() => setQuery(DEFAULT)}>
            Back to the trace's cluster
          </button>
        </div>
        {data && (
          <>
            <p className="mini pr-pool">
              {data.rawTb.toLocaleString("en-US")} TB raw, about{" "}
              {Math.round(data.dataTb).toLocaleString("en-US")} TB of data. Reprotecting a drive
              takes about {oneFigure(data.driveRepairHours)} h and a node about{" "}
              {oneFigure(data.nodeRepairHours)} h; rebuilding one drive inside a RAID box takes
              about {oneFigure(data.raidRepairHours)} h.
            </p>
            <div className="uc-build pr-table-wrap">
              <table className="pr-table">
                <thead>
                  <tr>
                    <th>Policy</th>
                    <th>Survives</th>
                    <th>Stripe</th>
                    <th>Mean time to data loss</th>
                    <th>Odds in 1 year</th>
                    <th>Odds in 5 years</th>
                    <th>Most likely way to lose data</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r) => (
                    <Row key={r.id} r={r} />
                  ))}
                </tbody>
                <tbody className="pr-compare">
                  <Row r={data.comparison} />
                </tbody>
              </table>
            </div>
            <p className="mini pr-caveat">{data.caveat}</p>
            <details className="pr-constants">
              <summary>Inputs and where they come from</summary>
              <ul>
                {data.constants.map((c) => (
                  <li key={c.id}>
                    <strong>
                      {c.id}: {c.value.toLocaleString("en-US")} {c.unit}
                    </strong>
                    {c.estimated ? " (estimate)" : ""}. {c.source}
                  </li>
                ))}
              </ul>
            </details>
          </>
        )}
      </div>
      <DurabilitySection pool={query} defaultPool={same(query, DEFAULT)} />
      <FileSizeSection pool={query} defaultPool={same(query, DEFAULT)} />
    </div>
  );
}

import type { RunSummary, Scenario } from "../types";

// The lab's inputs: the distribution voltage, the four stage efficiencies in
// parts per thousand, and the power entering the rack busbar. Each change is
// a new scenario; the page runs it through the backend's ledger and plays the
// result on the map. The bounds mirror the backend's Scenario model, which is
// what enforces them.

type Key = keyof Scenario;

const FIELDS: { key: Key; label: string; min: number; max: number; step: number }[] = [
  { key: "busVolts", label: "Distribution voltage, volts DC", min: 48, max: 800, step: 1 },
  { key: "busbarWatts", label: "Power into the rack busbar, watts", min: 0, max: 1000000, step: 1000 },
  { key: "rectifierPermille", label: "Rectifier efficiency, per thousand", min: 950, max: 995, step: 1 },
  { key: "buswayPermille", label: "Row busway efficiency, per thousand", min: 980, max: 999, step: 1 },
  { key: "dcdcPermille", label: "DC/DC at the load, per thousand", min: 950, max: 990, step: 1 },
  { key: "vrmPermille", label: "Regulator at the chip, per thousand", min: 880, max: 950, step: 1 },
];

const nf = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const kw = (w: number) => `${nf.format(w / 1000)} kW`;

export function LabControls({
  scenario,
  summary,
  onChange,
}: {
  scenario: Scenario;
  summary: RunSummary | null;
  onChange: (next: Scenario) => void;
}) {
  return (
    <>
      <div className="lab-controls">
        {FIELDS.map((f) => (
          <label className="field" key={f.key}>
            {f.label}
            <input
              type="number"
              className={`lab-input-${f.key}`}
              min={f.min}
              max={f.max}
              step={f.step}
              value={scenario[f.key]}
              onChange={(e) => {
                const v = Math.round(Number(e.target.value));
                if (!Number.isFinite(v)) return;
                onChange({ ...scenario, [f.key]: Math.min(f.max, Math.max(f.min, v)) });
              }}
            />
          </label>
        ))}
      </div>
      {summary && (
        <p className="lab-run-stats">
          This run in steady state: <strong>{kw(summary.deliveredWatts)}</strong> reaches
          the GPUs from <strong>{kw(summary.gridWatts)}</strong> at the grid (
          <strong>{nf.format(summary.endToEndPercent)}%</strong> end to end). The
          busbar carries <strong>{nf.format(summary.busbarAmps)} A</strong> and holds{" "}
          <strong>{nf.format(summary.busbarCopperKg)} kg</strong> of copper.
          Efficiency points spent: <strong>{summary.pointsSpent}</strong> (
          {summary.upstreamPoints} before the busbar, {summary.downstreamPoints} after).
        </p>
      )}
    </>
  );
}

import type { ThermalBlock, ThermalSummary } from "../types";

export type FanPolicy = "coolDrives" | "holdFans";

const POLICIES: { id: FanPolicy; label: string }[] = [
  { id: "coolDrives", label: "Raise the fans for the drives" },
  { id: "holdFans", label: "Hold the fans, let the drives slow" },
];

// The front bays as a heat source (DCI-178). Every number is the backend's.
export function ThermalPanel({
  summary,
  block,
  policy,
  onPolicy,
}: {
  summary: ThermalSummary;
  block: ThermalBlock | null;
  policy: FanPolicy;
  onPolicy: (p: FanPolicy) => void;
}) {
  const p = block?.[policy] ?? null;
  const rows: [string, string][] = p && block
    ? [
        ["asked of each drive", `${block.driveDemandWatts.toFixed(0)} W`],
        ["drawn by each drive", `${p.driveWatts.toFixed(2)} W`],
        ["drive throughput (assumed)", `${p.throughputPercent.toFixed(0)}%`],
        ["drive temperature", `${p.driveTempC.toFixed(1)} °C`],
        ["processor temperature", `${p.cpuTempC.toFixed(1)} °C`],
        ["processor inlet rise from drives", `${p.preheatKelvin.toFixed(1)} K`],
        ["airflow", `${p.airflowCfm.toFixed(1)} CFM`],
        ["fan power", `${p.fanWatts.toFixed(1)} W`],
        ["set the fan speed", p.binds === "drives" ? "the drives" : "the processors"],
      ]
    : [];
  return (
    <section className="thermal-panel" aria-label="Drive heat">
      <h2>
        {block ? block.driveCount : 40} drives in front of the processors, {summary.ambientC.toFixed(0)} °C room
      </h2>
      <div className="scenario-picker" role="group" aria-label="Fan policy">
        {POLICIES.map((x) => (
          <button
            key={x.id}
            className={policy === x.id ? "active" : ""}
            aria-pressed={policy === x.id}
            onClick={() => onPolicy(x.id)}
          >
            {x.label}
          </button>
        ))}
      </div>
      {block ? <p>{block.note}</p> : <p>The host is not powered at this step, so the drives give off nothing.</p>}
      {rows.length > 0 && (
        <dl className="thermal-figures">
          {rows.map(([name, value]) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <p>{summary.finding}</p>
      <p>
        Fans cooling flat-out drives draw {summary.fanRatio.toFixed(2)} times as much at 35 °C as at 25 °C
        ({summary.fanRatioLaminar.toFixed(2)} times if the flow past the drives is laminar).
      </p>
      <p>{summary.robustness}</p>
      <p>{summary.assumption}</p>
      <details>
        <summary>Constants behind these figures</summary>
        <dl className="thermal-constants">
          {summary.constants.map((c) => (
            <div key={c.name}>
              <dt>{`${c.name}: ${c.value} ${c.unit}`.trim()}</dt>
              <dd>{c.basis}</dd>
            </div>
          ))}
        </dl>
      </details>
      <p className="mini">
        A separate steady-state model. It does not change the server power counter or any memory figure.
      </p>
    </section>
  );
}

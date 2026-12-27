import type { TimeRange, ValueResponse, ValueRow } from "../types";

function seconds(r: TimeRange): string {
  if (r.highSeconds === 0) return "no added time";
  return `${r.lowSeconds.toFixed(0)} to ${r.highSeconds.toFixed(0)} s longer`;
}

function Job({ name, range, max }: { name: string; range: TimeRange; max: number }) {
  return (
    <>
      <div className="mini">
        {name}: {seconds(range)} (estimate)
      </div>
      <div className="value-track" aria-hidden="true">
        <span className="value-high" style={{ width: `${(100 * range.highSeconds) / max}%` }} />
        <span style={{ width: `${(100 * range.lowSeconds) / max}%` }} />
      </div>
    </>
  );
}

const costs = (r: ValueRow) => r.processorJob.highSeconds > 0 || r.cardJob.highSeconds > 0;

export function ValuePanel({ value, scenario }: { value: ValueResponse; scenario: string }) {
  const slower = value.rows.filter(costs);
  const unchanged = value.rows.filter((r) => !costs(r));
  const max = Math.max(1, ...slower.flatMap((r) => [r.processorJob.highSeconds, r.cardJob.highSeconds]));
  const minutes = Math.max(...value.rows.map((r) => r.jobSeconds)) / 60;
  return (
    <section className="an-panel value-panel">
      <h2>What the bigger adapter buys</h2>
      <p className="mini">
        Extra time on a {minutes.toFixed(0)}-minute render without the {value.baselineAdapterWatts} W
        adapter, for a job that waits on the processor and one that waits on the card.
      </p>
      {slower.map((r) => (
        <div key={r.scenario} className={r.scenario === scenario ? "value-row value-current" : "value-row"}>
          <div className="value-title">{r.title}</div>
          <Job name="Processor job" range={r.processorJob} max={max} />
          <Job name="GPU job" range={r.cardJob} max={max} />
        </div>
      ))}
      <p className="mini">
        No added time (estimate): {unchanged.map((r) => r.title).join("; ")}.
      </p>
      <p className="mini">{value.note}</p>
    </section>
  );
}

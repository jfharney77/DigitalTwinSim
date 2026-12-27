import type { JoinPlanRow, JoinPreset, JoinsResponse } from "../types";

// DCI-398: which join order and distribution the planner picks. Every number
// is the backend's /api/joins answer. The three switches choose one of the
// presets that answer carries, so nothing is fetched when they change.

export interface JoinSwitches {
  returnsStats: boolean;
  broadcastCapMb: number;
  perNodeMemoryGb: number;
}

const gb = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2 });
const n = (x: number) => x.toLocaleString("en-US");
const cap = (mb: number) => (mb >= 1000 ? `${gb(mb / 1000)} GB` : `${mb} MB`);
const NAME: Record<string, string> = {
  orders: "orders",
  customers: "customers",
  returns: "returns",
  intermediate: "the joined rows",
};

export function presetFor(data: JoinsResponse, s: JoinSwitches): JoinPreset {
  return (
    data.presets.find(
      (p) =>
        p.returnsStats === s.returnsStats &&
        p.broadcastCapMb === s.broadcastCapMb &&
        p.perNodeMemoryGb === s.perNodeMemoryGb,
    ) ?? data.presets[0]
  );
}

export function defaultSwitches(data: JoinsResponse): JoinSwitches {
  const p = data.presets[0];
  return { returnsStats: p.returnsStats, broadcastCapMb: p.broadcastCapMb, perNodeMemoryGb: p.perNodeMemoryGb };
}

function status(plan: JoinPlanRow, preset: JoinPreset): string {
  const passes = Math.max(...(preset.spillPasses[plan.id] ?? [0]));
  const parts: string[] = [];
  if (plan.id === preset.ran) parts.push("runs");
  if (plan.id === preset.best && preset.best !== preset.ran) parts.push("full statistics would pick this");
  if (!preset.allowed.includes(plan.id)) parts.push("over the broadcast cap");
  if (!preset.fitting.includes(plan.id)) {
    parts.push(
      passes > 0
        ? `does not fit in memory, ${passes} spill ${passes === 1 ? "pass" : "passes"}`
        : "does not fit in memory",
    );
  }
  return parts.join("; ");
}

export function JoinPlanPanel({
  data,
  switches,
  onSwitches,
}: {
  data: JoinsResponse;
  switches: JoinSwitches;
  onSwitches: (next: JoinSwitches) => void;
}) {
  const preset = presetFor(data, switches);
  const ran = data.plans.find((p) => p.id === preset.ran)!;
  const best = data.plans.find((p) => p.id === preset.best)!;
  const caps = [...new Set(data.presets.map((p) => p.broadcastCapMb))];
  const memories = [...new Set(data.presets.map((p) => p.perNodeMemoryGb))];
  const noneFits = preset.fitting.length === 0;
  return (
    <section className="jp-panel">
      <h3>Which join plan runs</h3>
      <div className="jp-totals">
        <div>
          Runs: <strong className="jp-ran">{ran.joinOrder}</strong>, {ran.joinDistribution.join(" then ")}.
          Rows after the first join: <strong>{n(ran.intermediateRowsM)} M</strong>. Moved between workers:{" "}
          <strong className="jp-ran-gb">{gb(ran.shuffledGb)} GB</strong>.
        </div>
        <div>
          {preset.chosenBy === "syntactic"
            ? "The returns table has no statistics, so the planner keeps the order the query is written in."
            : "Every table has statistics, so the planner compares the orders and takes the cheapest it is allowed."}{" "}
          {preset.gapGb > 0 &&
            `With statistics on every table it would run ${best.joinOrder}, ${best.joinDistribution.join(" then ")}: ${gb(best.shuffledGb)} GB, ${gb(preset.gapGb)} GB less.`}
        </div>
        {noneFits && (
          <div className="jp-nofit">
            No plan fits in {gb(preset.perNodeMemoryGb)} GB a worker. Trino kills the query unless spill is
            turned on.
          </div>
        )}
      </div>
      <div className="jp-switches">
        <label>
          <input
            type="checkbox"
            checked={switches.returnsStats}
            onChange={(e) => onSwitches({ ...switches, returnsStats: e.target.checked })}
          />{" "}
          ANALYZE has been run on the returns table
        </label>
        <label>
          Broadcast cap{" "}
          <select
            value={switches.broadcastCapMb}
            onChange={(e) => onSwitches({ ...switches, broadcastCapMb: Number(e.target.value) })}
          >
            {caps.map((v) => (
              <option key={v} value={v}>
                {cap(v)}
                {v === caps[0] ? " (Trino's default)" : ""}
              </option>
            ))}
          </select>
        </label>
        <label>
          Query memory per worker{" "}
          <select
            value={switches.perNodeMemoryGb}
            onChange={(e) => onSwitches({ ...switches, perNodeMemoryGb: Number(e.target.value) })}
          >
            {memories.map((v) => (
              <option key={v} value={v}>
                {gb(v)} GB{v === memories[0] ? ` (30% of an assumed ${data.heapGb} GB heap)` : ""}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div>
        Into the join:{" "}
        {data.relations
          .map(
            (r) =>
              `${r.label}, ${n(r.rowsM)} M rows at ${r.bytesPerRow} B${r.widthIsEstimate ? " (estimate)" : ""}, ${gb(r.gb)} GB`,
          )
          .join("; ")}
        . {n(data.joinedRowsM)} M rows come out of either order.
      </div>
      <table>
        <thead>
          <tr>
            <th>Order</th>
            <th>First join</th>
            <th>Second join</th>
            <th>Rows between</th>
            <th>Between workers</th>
            <th>Hash tables per worker</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data.plans.map((p) => (
            <tr
              key={p.id}
              className={p.id === preset.ran ? "jp-used" : p.id === preset.best ? "jp-best" : undefined}
              data-plan={p.id}
            >
              <td>{p.joinOrder}</td>
              {p.steps.map((s, i) => (
                <td key={i}>
                  {s.distribution}, builds on {NAME[s.build] ?? s.build}
                </td>
              ))}
              <td>{n(p.intermediateRowsM)} M</td>
              <td>{gb(p.shuffledGb)} GB</td>
              <td>{gb(p.peakGbPerWorker)} GB</td>
              <td>{status(p, preset)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        A broadcast sends less than a partitioned join while the build side is under{" "}
        {gb(data.breakEvenBuildGb)} GB here: the 48 GB of orders divided by {data.workers - 1}, one less
        than the number of workers. At {gb(data.perNodeMemoryGb)} GB a worker, a broadcast of up to{" "}
        {n(data.broadcastRowLimitM)} M returns rows fits.
      </p>
      <p className="mini">{data.note}</p>
      <p className="mini">Estimates, not Trino's or Dell's figures: {data.estimates.join(" ")}</p>
      <p className="mini">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}

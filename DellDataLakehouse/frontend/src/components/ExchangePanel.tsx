import type { ExchangeResponse, JoinPlan } from "../types";

// TI-069: what the two joins move between workers. Every number is the
// backend's /api/exchange answer; this draws it and picks the plans.

export interface ExchangeInputs {
  customers?: JoinPlan;
  returns?: JoinPlan;
  limit_gb?: number;
}

const LIMITS = [8, 4, 0.25];
const PLAN_NAME: Record<JoinPlan, string> = {
  partitioned: "Partitioned (both sides)",
  broadcast: "Broadcast (small side)",
};
const gb = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2 });
const n = (x: number) => x.toLocaleString("en-US");

export function ExchangePanel({
  data,
  inputs,
  onInputs,
}: {
  data: ExchangeResponse;
  inputs: ExchangeInputs;
  onInputs: (next: ExchangeInputs) => void;
}) {
  return (
    <section className="xc-panel">
      <h3>What the join moves between the {data.workers} workers</h3>
      <div className="xc-totals">
        <div>
          Moved from the sources to the engine: <strong>{gb(data.movedFromSourcesGb)} GB</strong>
        </div>
        <div>
          Moved between workers: <strong className="xc-between">{gb(data.movedBetweenWorkersGb)} GB</strong>
          {data.fits ? "" : ". A join does not fit in worker memory under either plan shown, so this query would fail."}
        </div>
      </div>
      <label>
        Query memory limit per worker{" "}
        <select
          value={inputs.limit_gb ?? ""}
          onChange={(e) =>
            onInputs({ ...inputs, limit_gb: e.target.value ? Number(e.target.value) : undefined })
          }
        >
          <option value="">30% of an assumed {data.heapGb} GB heap</option>
          {LIMITS.map((v) => (
            <option key={v} value={v}>
              {v} GB
            </option>
          ))}
        </select>
      </label>
      {data.joins.map((j) => (
        <div key={j.id} className={`xc-join xc-${j.id}`}>
          <h4>{j.title}</h4>
          <div>
            {j.probeLabel}: {n(j.probeRowsM)} M rows at {j.probeBytesPerRow} B, {gb(j.probeGb)} GB.{" "}
            {j.buildLabel}: {n(j.buildRowsM)} M rows at {j.buildBytesPerRow} B, {gb(j.buildGb)} GB.
          </div>
          <table>
            <thead>
              <tr>
                <th>Plan</th>
                <th>Sent between workers</th>
                <th>Memory per worker, limit {gb(data.memoryLimitGb)} GB</th>
              </tr>
            </thead>
            <tbody>
              {j.options.map((o) => (
                <tr key={o.plan} className={o.plan === j.used ? "xc-used" : undefined}>
                  <td>
                    <label>
                      <input
                        type="radio"
                        name={`xc-${j.id}`}
                        checked={j.requested === o.plan}
                        onChange={() => onInputs({ ...inputs, [j.id]: o.plan })}
                      />{" "}
                      {PLAN_NAME[o.plan]}
                    </label>
                  </td>
                  <td>{gb(o.sentGb)} GB</td>
                  <td>
                    {gb(o.memoryPerWorkerGb)} GB{o.fits ? "" : ", over the limit"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {j.refused && (
            <div className="xc-refused">
              Broadcast refused: the build side does not fit, so this join runs partitioned.
            </div>
          )}
          {j.used === "broadcast" && j.overBroadcastCap && (
            <div className="mini">
              The build side is over the default {data.broadcastCapGb * 1000} MB broadcast cap, so this plan
              needs join_max_broadcast_table_size raised.
            </div>
          )}
        </div>
      ))}
      <p className="mini">{data.projectionNote}</p>
      <p className="mini">{data.note}</p>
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

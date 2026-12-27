import { useState } from "react";
import type { Constant, Limiter, Pool, SweepRow } from "../types";

const LIMITER: Record<Limiter, string> = {
  disk: "disk",
  cpu: "processor",
  network: "network",
};

const fmt = (v: number) => v.toLocaleString("en-US");

/**
 * The one constant the reader can move. Every row is computed by the engine
 * (`ceilingSweep` in the trace response); this component only chooses which
 * row to show.
 */
export function CeilingSweep({
  sweep,
  pools,
  constant,
}: {
  sweep: SweepRow[];
  pools: Pool[];
  constant: Constant | null;
}) {
  const initial = Math.max(0, sweep.findIndex((r) => r.isDefault));
  const [index, setIndex] = useState(initial);
  if (sweep.length === 0) return null;
  const row = sweep[Math.min(index, sweep.length - 1)];
  return (
    <section className="sweep" aria-label="Move the per-core constant">
      <h3>Move the one constant</h3>
      <p className="mini">
        The model gives every processor core the same read rate, so sixteen
        cores against eight is the only difference between the two hard-disk
        pools. That per-core rate is an estimate with no published basis.
        Change it and see which ceiling binds on each pool.
      </p>
      <div className="sweep-buttons" role="group" aria-label="MB/s per core">
        {sweep.map((r, i) => (
          <button
            key={r.mbpsPerCore}
            type="button"
            aria-pressed={i === index}
            className={i === index ? "active" : ""}
            onClick={() => setIndex(i)}
          >
            {r.mbpsPerCore}
            {r.isDefault ? " (trace)" : ""}
          </button>
        ))}
        <span className="mini">{constant ? constant.unit : "MB/s per core"}</span>
      </div>
      <table className="sweep-out">
        <thead>
          <tr>
            <th scope="col">Node pool</th>
            <th scope="col">Cores per node</th>
            <th scope="col">Read ceiling</th>
            <th scope="col">Limited by</th>
          </tr>
        </thead>
        <tbody>
          {row.pools.map((sp) => {
            const pool = pools.find((p) => p.id === sp.poolId);
            return (
              <tr key={sp.poolId}>
                <th scope="row">{pool?.name ?? sp.poolId}</th>
                <td>{pool?.coresPerNode ?? "—"}</td>
                <td>{fmt(sp.readMbps)} MB/s</td>
                <td className={`sweep-${sp.readLimiter}`}>{LIMITER[sp.readLimiter]}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mini">
        At {row.mbpsPerCore} MB/s per core. All figures illustrative.
        {constant ? ` ${constant.blurb}` : ""}
      </p>
    </section>
  );
}

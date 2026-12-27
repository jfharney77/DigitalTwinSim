import type { Placement, TopologyModel, TopologyState } from "../types";

// Placement by server (DCI-103). Off, the day plays as it always has. On, the
// backend runs the same scheduler with placement as a choice: on the first
// free GPUs (the day as served, now showing which servers each gang spans),
// or by best fit over servers, with or without consolidation. Every figure
// here is read from the trace step or the model the backend serves.

export interface TopologyChoice {
  on: boolean;
  day: string;
  placement: Placement;
  consolidate: boolean;
}

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

export function TopologyPanel({
  choice,
  model,
  state,
  onChoose,
}: {
  choice: TopologyChoice;
  model: TopologyModel | null;
  state: TopologyState | null;
  onChoose: (next: TopologyChoice) => void;
}) {
  const set = (patch: Partial<TopologyChoice>) => onChoose({ ...choice, on: true, ...patch });
  return (
    <section className="an-panel topology-panel">
      <h2>Placement by server</h2>
      <div className="btnrow" role="group" aria-label="Placement">
        <button
          className={choice.on ? "" : "primary"}
          aria-pressed={!choice.on}
          onClick={() => onChoose({ ...choice, on: false })}
        >
          As served
        </button>
        <button
          className={choice.on && choice.placement === "flat" ? "primary" : ""}
          aria-pressed={choice.on && choice.placement === "flat"}
          onClick={() => set({ placement: "flat" })}
        >
          First free GPU
        </button>
        <button
          className={choice.on && choice.placement === "node" ? "primary" : ""}
          aria-pressed={choice.on && choice.placement === "node"}
          onClick={() => set({ placement: "node" })}
        >
          Best fit by server
        </button>
      </div>
      {!choice.on && (
        <div className="mini" style={{ marginTop: 8 }}>
          The scheduler here places a gang on the first free GPUs, whichever
          server they are in, and every 8-GPU gang of the day spans two
          servers: a broken outline on the map. Its gradient exchange then
          crosses the network instead of NVLink. The other settings show
          where each gang lands and what placing by server changes.
        </div>
      )}
      {choice.on && (
        <>
          <div className="btnrow" role="group" aria-label="Which day" style={{ marginTop: 8 }}>
            <button
              className={choice.day === "day" ? "primary" : ""}
              aria-pressed={choice.day === "day"}
              onClick={() => set({ day: "day" })}
            >
              The twin's day
            </button>
            <button
              className={choice.day === "the-split-gang" ? "primary" : ""}
              aria-pressed={choice.day === "the-split-gang"}
              onClick={() => set({ day: "the-split-gang" })}
            >
              The split-gang day
            </button>
          </div>
          {choice.placement === "node" && (
            <label className="field topology-consolidate" style={{ marginTop: 8 }}>
              <input
                type="checkbox"
                checked={choice.consolidate}
                onChange={(e) => set({ consolidate: e.target.checked })}
              />{" "}
              Consolidate: move small jobs to free a whole server
            </label>
          )}
        </>
      )}
      {choice.on && state && (
        <div className="topology-step">
          <div className="stat">
            <span>workloads spanning servers</span>
            <span>{state.gangsStraddling}</span>
          </div>
          <div className="stat">
            <span>GPUs stranded for a gang</span>
            <span>{state.gpusStrandedForGangs}</span>
          </div>
          <div className="stat">
            <span>lost to consolidation</span>
            <span>{state.consolidationLostGpuMinutes} GPU-min</span>
          </div>
          <div className="stat">
            <span>waiting on the network (estimate)</span>
            <span>{state.straddleCostGpuMinutes.toLocaleString("en-US")} GPU-min</span>
          </div>
          <div className="stat">
            <span>projects waiting in quota</span>
            <span>{state.guaranteesViolated}</span>
          </div>
          <p className="mini topology-note">{state.placementNote}</p>
          {state.consolidations.map((c) => (
            <p key={`${c.gang}-${c.node}`} className="mini topology-move">
              Consolidation priced for {c.gang}: empty server {c.node} by moving{" "}
              {c.movers.join(", ")}. Cost {c.costGpuMinutes} GPU-min against{" "}
              {c.benefitGpuMinutes.toLocaleString("en-US")} of waiting:{" "}
              {c.moved ? "moved" : "not moved"}.
            </p>
          ))}
        </div>
      )}
      {choice.on && model && (
        <div className="mini topology-model" style={{ marginTop: 8 }}>
          <p>
            Split across two servers, the all-reduce's bandwidth term takes{" "}
            {model.ratioHierarchicalTwoServers.toFixed(2)} times as long with a
            hierarchical all-reduce and {model.ratioFlatRingTwoServers.toFixed(0)} times
            with a flat ring (NVLink {model.nvlinkGbPerS} GB/s against{" "}
            {model.scaleOutGbPerS} GB/s per GPU each way).
          </p>
          {model.gangs.length > 0 && (
            <table className="fleet-table topology-gangs">
              <thead>
                <tr>
                  <th>Gang</th>
                  <th>f</th>
                  <th>Step, split</th>
                  <th>Worth waiting up to</th>
                </tr>
              </thead>
              <tbody>
                {model.gangs.map((g) => (
                  <tr key={g.jobId}>
                    <td>{g.jobId}</td>
                    <td>{g.commFraction}</td>
                    <td>
                      x{g.sigmaHierarchical.toFixed(2)} (ring x{g.sigmaFlatRing.toFixed(2)})
                    </td>
                    <td>
                      {Math.round(g.waitWorthHierarchicalMinutes)} min (ring{" "}
                      {Math.round(g.waitWorthFlatRingMinutes)})
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p>
            A steady-state simulation of an invented job mix ({model.simulatedHours.toLocaleString("en-US")}{" "}
            hours, three seeds) compares the rules at 80% load:
          </p>
          <table className="fleet-table topology-frag">
            <thead>
              <tr>
                <th>Placement</th>
                <th>8-GPU wait</th>
                <th>Stranded</th>
                <th>Spanning</th>
              </tr>
            </thead>
            <tbody>
              {model.fragmentation
                .filter((r) => r.load === 0.8)
                .map((r) => (
                  <tr key={r.placement}>
                    <td>{r.placement}</td>
                    <td>{r.waitGangMinutes.toFixed(1)} min</td>
                    <td>{pct(r.strandedShare)}</td>
                    <td>{pct(r.straddlingShare)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="topology-estimates">
            {model.estimates.map((e) => (
              <p key={e.id}>
                {e.name}: {e.value} {e.unit}. {e.basis}
              </p>
            ))}
            {model.caveats.map((c) => (
              <p key={c}>{c}</p>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

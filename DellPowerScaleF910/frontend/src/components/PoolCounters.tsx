import type { ExpandPhase, ExpandState, HealStep } from "../types";
import { healVerdict } from "../healGauge";

const PHASE_LABEL: Record<ExpandPhase, string> = {
  running: "running on one pool",
  rack: "new nodes racked",
  join: "joined, not pooled",
  pool: "second pool formed",
  policy: "policy written",
  move: "moving data, online",
  tiered: "two pools, one namespace",
  stranded: "stranded, no pool",
};

/** Every figure here is read from the trace step; nothing is computed. */
export function PoolCounters({
  state,
  stepIndex,
  stepCount,
  level,
  heal,
}: {
  // The step's heal figures from /api/heal; absent until they load.
  heal?: HealStep | null;
  state: ExpandState | null;
  stepIndex: number;
  stepCount: number;
  level: number;
}) {
  const move = state?.moves[0] ?? null;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "none"}</span>
      </div>
      <div className="stat">
        <span>namespaces</span>
        <span className="stat-hero">{state ? state.namespaces : "none"}</span>
      </div>
      <div className="stat">
        <span>node pools</span>
        <span className="stat-hero">{state ? state.pools : "none"}</span>
      </div>
      <div className="stat">
        <span>nodes in the cluster</span>
        <span>{state ? state.clusterNodes : "none"}</span>
      </div>
      <div className="stat">
        <span>nodes in no pool</span>
        <span>
          {!state
            ? "none"
            : state.unprovisionedNodes === 0
              ? "0"
              : `${state.unprovisionedNodes}, not writable`}
        </span>
      </div>
      <div className="stat">
        <span>usable capacity</span>
        <span>{state ? `${state.usableTb} TB` : "none"}</span>
      </div>
      <div className="stat">
        <span>file data</span>
        <span>{state ? `${state.usedTb} TB, ${state.usedPercent}%` : "none"}</span>
      </div>
      <div className="stat heal-stat">
        <span>can lose a node and heal</span>
        <span>
          {heal ? healVerdict(heal.pools, heal.worstPoolId, heal.worstMarginTb) : "none"}
        </span>
      </div>
      <div className="stat">
        <span>policy move</span>
        <span>
          {move ? `${move.movedTb} of ${move.selectedTb} TB` : "no policy"}
        </span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>

      {state && (
        <>
          <h2 className="pool-heading">Node pools</h2>
          <table className="pool-table">
            <thead>
              <tr>
                <th scope="col">Pool</th>
                <th scope="col">Nodes</th>
                <th scope="col">Usable</th>
                <th scope="col">Used</th>
              </tr>
            </thead>
            <tbody>
              {state.nodePools.map((p) => (
                <tr key={p.id} className={p.provisioned ? "" : "pool-waiting"}>
                  <th scope="row">{p.model}</th>
                  <td>{p.nodeIds.length}</td>
                  <td>{p.provisioned ? `${p.usableTb} TB` : "no pool"}</td>
                  <td>
                    {p.provisioned ? `${p.usedTb} TB, ${p.usedPercent}%` : "not writable"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {heal && (
            <>
              <h2 className="pool-heading">Room to lose a node</h2>
              <table className="pool-table heal-table">
                <thead>
                  <tr>
                    <th scope="col">Pool</th>
                    <th scope="col">Heal line</th>
                    <th scope="col">Margin</th>
                  </tr>
                </thead>
                <tbody>
                  {heal.pools.map((p) => (
                    <tr key={p.poolId} className={p.provisioned ? "" : "pool-waiting"}>
                      <th scope="row">{p.model}</th>
                      <td>
                        {p.provisioned ? `${p.healLineTb} TB, ${p.healLinePercent}%` : "no pool"}
                      </td>
                      <td>
                        {!p.provisioned
                          ? "holds no data"
                          : p.healMarginTb < 0
                            ? `${Math.abs(p.healMarginTb)} TB over`
                            : `${p.healMarginTb} TB under`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mini pool-note">
                The heal line is the most a pool can hold and still rebuild
                its protection after losing a node. It is this twin's
                estimate and a best case, not a Dell figure.
              </p>
            </>
          )}

          <h2 className="pool-heading">Where each directory sits</h2>
          <table className="pool-table">
            <thead>
              <tr>
                <th scope="col">Path</th>
                <th scope="col">Pool</th>
                <th scope="col">Data</th>
              </tr>
            </thead>
            <tbody>
              {state.placements.map((p) => (
                <tr key={`${p.path}-${p.poolId}`}>
                  <th scope="row">{p.path}</th>
                  <td>
                    {state.nodePools.find((pool) => pool.id === p.poolId)?.model ?? p.poolId}
                  </td>
                  <td>{p.tb} TB</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <div className="mini pool-note">
        {level <= 2 ? (
          <>
            A namespace is the one shared tree of folders. A node pool is a
            group of nodes alike enough to share files between them. Watch
            the node pools row go from 1 to 2 while namespaces stays at 1
            and the list of paths stays the same. The two pools' data always
            adds up to the same total. Capacities, directory sizes and times
            are illustrative. Usable capacity is worked out by this twin
            from the default protection level and is not a Dell figure.
          </>
        ) : (
          <>
            Node pools goes from 1 to 2 while namespaces holds at 1 and the
            path list does not change. The two pools' data sums to the same
            total on every step. Capacities, directory sizes and times are
            illustrative; usable capacity is this twin's upper bound at the
            default +2d:1n, derived in the README, not a Dell figure.
          </>
        )}
      </div>
    </div>
  );
}

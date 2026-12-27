import type { QueryPhase, QueryState, RewriteCost, SourceLedger } from "../types";
import { paybackLine, rewriteLine, savingLine } from "../rewriteView";

const PHASE_LABEL: Record<QueryPhase, string> = {
  idle: "idle: data at rest",
  parse: "parsing",
  plan: "planning",
  pushdown: "pushing predicates down",
  scan: "workers scanning",
  join: "joining at the engine",
  result: "returning the result",
  done: "done: ledger closed",
};

const n = (x: number) => x.toLocaleString("en-US");
const gb = (x: number) =>
  x.toLocaleString("en-US", { maximumFractionDigits: 2 });

function fmtElapsed(ms: number): string {
  if (ms < 1000) return `t+${ms} ms`;
  return `t+${Math.round(ms / 100) / 10} s`;
}

export function QueryCounters({
  state,
  ledger,
  lakeNote,
  betweenWorkersGb,
  rewrite,
  stepIndex,
  stepCount,
}: {
  state: QueryState | null;
  ledger: SourceLedger[];
  lakeNote?: string;
  betweenWorkersGb?: number;
  // DCI-304: set while the rewritten trace is showing.
  rewrite?: RewriteCost;
  stepIndex: number;
  stepCount: number;
}) {
  const planned = !!state && state.rowsInScopeM > 0;
  const pending = state
    ? state.rowsInScopeM - state.rowsLeftAtSourceM - state.rowsMovedToEngineM
    : 0;
  // Which sources the trace has read so far: the cumulative split count
  // says how far down the ledger the scan has got.
  const active = new Set(state?.activeRegions ?? []);
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat hero-zero">
        <span>copied to a warehouse first</span>
        <span>{state ? `${n(state.copiedToWarehouseGb)} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>copy an extract-and-load design makes</span>
        <span>{planned ? `${n(state!.warehouseCopyAvoidedGb)} GB` : "—"}</span>
      </div>
      <div className="stat">
        <span>rows in scope</span>
        <span>{planned ? `${n(state!.rowsInScopeM)} M` : "—"}</span>
      </div>
      <div className="stat">
        <span>rows left at the source</span>
        <span>{state ? `${n(state.rowsLeftAtSourceM)} M` : "0 M"}</span>
      </div>
      <div className="stat">
        <span>rows moved to the engine</span>
        <span>{state ? `${n(state.rowsMovedToEngineM)} M` : "0 M"}</span>
      </div>
      <div className="stat">
        <span>rows not yet scanned</span>
        <span>{planned ? `${n(pending)} M` : "—"}</span>
      </div>
      <div className="stat">
        <span>bytes moved to the engine</span>
        <span>{state ? `${gb(state.movedToEngineGb)} GB` : "0 GB"}</span>
      </div>
      {betweenWorkersGb !== undefined && (
        <div className="stat xc-stat">
          <span>moved between workers</span>
          <span>{gb(betweenWorkersGb)} GB</span>
        </div>
      )}
      <div className="stat">
        <span>sources that accepted the predicate</span>
        <span>{state ? `${state.sourcesWithPushdown} of 3` : "—"}</span>
      </div>
      <div className="stat">
        <span>splits done</span>
        <span>
          {planned ? `${n(state!.splitsDone)} / ${n(state!.splitsPlanned)}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>workers scanning</span>
        <span>{state ? state.workersScanning : 0}</span>
      </div>
      <div className="stat">
        <span>rows discarded at the engine</span>
        <span>{state ? `${n(state.rowsDiscardedAtEngineM)} M` : "0 M"}</span>
      </div>
      <div className="stat">
        <span>rows out of the join</span>
        <span>{state ? `${n(state.rowsJoinedM)} M` : "0 M"}</span>
      </div>
      <div className="stat">
        <span>result rows</span>
        <span>{state ? n(state.resultRows) : "0"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedMs) : "t+0 ms"}</span>
      </div>
      {rewrite && (
        <>
          <div className="stat rw-stat">
            <span>one-time rewrite (estimate)</span>
            <span>{rewriteLine(rewrite)}</span>
          </div>
          <div className="stat rw-stat">
            <span>saved by each later query</span>
            <span>{savingLine(rewrite)}</span>
          </div>
          <div className="stat rw-stat">
            <span>rewrite paid back after</span>
            <span>{paybackLine(rewrite)}</span>
          </div>
        </>
      )}
      {ledger.length > 0 && (
        <table className="cmp-table">
          <thead>
            <tr>
              <th>source</th>
              <th>rows, M</th>
              <th>left</th>
              <th>moved</th>
              <th>GB</th>
            </tr>
          </thead>
          <tbody>
            {ledger.map((row) => (
              <tr
                key={row.id}
                className={active.has(row.regionId) ? "cmp-live" : undefined}
                title={`${row.system}. ${row.mechanism}`}
              >
                <td>
                  {row.id}
                  {row.pushdown ? "" : " (no pushdown)"}
                  {rewrite && row.id === "returns"
                    ? ` (rewritten: ${rewrite.writeGb} GB written once, estimate)`
                    : ""}
                </td>
                <td>{n(row.rowsM)}</td>
                <td>{n(row.rowsLeftM)}</td>
                <td className="cmp-ours">{n(row.rowsMovedM)}</td>
                <td>{gb(row.movedGb)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {lakeNote && (
        <div className="mini sf-ledger-note">
          {ledger[0]?.id}: {lakeNote}.
        </div>
      )}
      <div className="mini formula">
        The ledger per source: rows left at the source + rows moved to the
        engine = rows at rest, exactly. A source that cannot take the
        predicate leaves 0 behind.
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from the three example tables, not typed in.
        Table sizes, selectivities, the 64 MB split size and the timings are
        illustrative; the mechanisms (partition pruning, predicate pushdown,
        a text table that can skip nothing) are the ones Trino documents.
        Dynamic filtering is not modelled.
      </div>
    </div>
  );
}

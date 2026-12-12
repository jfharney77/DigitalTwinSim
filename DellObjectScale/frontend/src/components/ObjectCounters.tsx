import type { KeyRow, ObjectPhase, ObjectState, RebalancePlan } from "../types";
import { counterLines } from "../rebalanceChart";

const PHASE_LABEL: Record<ObjectPhase, string> = {
  idle: "empty bucket",
  put: "bytes into a chunk",
  shard: "key hashed",
  index: "journaled and acknowledged",
  encode: "chunk erasure coded",
  grow: "bucket at scale",
  list: "listing",
  search: "metadata search",
  rebalance: "nodes added",
  get: "read back",
  "get-wide": "wide read",
};

const n = (x: number) => x.toLocaleString("en-US");

const DAY = 86_400;

function fmtElapsed(s: number): string {
  if (s < 60) return `t+${s} s`;
  if (s < 3600) return `t+${Math.floor(s / 60)} min ${s % 60} s`;
  if (s < DAY) return `t+${Math.floor(s / 3600)} h`;
  if (s < 365 * DAY) return `t+${Math.floor(s / DAY)} days`;
  return `t+${(s / (365 * DAY)).toFixed(1)} years`;
}

function fmtDuration(s: number): string {
  return s < 120 ? `${n(s)} s` : `${n(s)} s (${Math.round(s / 60)} min)`;
}

export function ObjectCounters({
  state,
  keys,
  rebalance = null,
  traceKey,
  stepIndex,
  stepCount,
}: {
  state: ObjectState | null;
  keys: KeyRow[];
  rebalance?: RebalancePlan | null;
  traceKey: string;
  stepIndex: number;
  stepCount: number;
}) {
  const resolving = !!state && state.lookupsPerKey > 0;
  const listed = !!state && state.listRequests > 0;
  const searched = !!state && state.searchRequests > 0;
  const moved = !!state && state.fragmentsMoved > 0;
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
        <span>namespace depth</span>
        <span>{state ? state.namespaceDepth : 1}</span>
      </div>
      <div className="stat hero-zero">
        <span>directories in the namespace</span>
        <span>{state ? state.directories : 0}</span>
      </div>
      <div className="stat">
        <span>objects in the bucket</span>
        <span>{state ? n(state.objects) : "0"}</span>
      </div>
      <div className="stat">
        <span>lookups to resolve this key</span>
        <span>{resolving ? state!.lookupsPerKey : "—"}</span>
      </div>
      <div className="stat">
        <span>lookups a directory tree would need</span>
        <span>{resolving ? state!.treeLookupsPerKey : "—"}</span>
      </div>
      <div className="stat">
        <span>partition of the object table</span>
        <span>
          {state && state.partition !== null ? `${state.partition} of 128` : "—"}
        </span>
      </div>
      <div className="stat hero-zero">
        <span>requests to list the bucket</span>
        <span>{listed ? n(state!.listRequests) : "—"}</span>
      </div>
      <div className="stat">
        <span>keys read by the listing</span>
        <span>{listed ? n(state!.keysEnumerated) : "—"}</span>
      </div>
      <div className="stat">
        <span>listing time</span>
        <span>{listed ? fmtDuration(state!.listSeconds) : "—"}</span>
      </div>
      <div className="stat hero-zero">
        <span>requests to search instead</span>
        <span>{searched ? n(state!.searchRequests) : "—"}</span>
      </div>
      <div className="stat">
        <span>keys returned by the search</span>
        <span>{searched ? n(state!.keysReturned) : "—"}</span>
      </div>
      <div className="stat">
        <span>search time</span>
        <span>{searched ? `${n(state!.searchMs)} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>nodes</span>
        <span>{state ? state.nodes : "—"}</span>
      </div>
      <div className="stat">
        <span>sealed chunks</span>
        <span>{state ? n(state.chunksSealed) : "0"}</span>
      </div>
      <div className="stat">
        <span>fragments stored</span>
        <span>{state ? n(state.fragmentsStored) : "0"}</span>
      </div>
      <div className="stat">
        <span>copies of the open chunk</span>
        <span>{state ? state.mirrorCopies : 0}</span>
      </div>
      <div className="stat">
        <span>losses tolerated</span>
        <span>
          {state
            ? `${state.fragmentLossesTolerated} pieces, ${state.nodeLossesTolerated} nodes`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>data in sealed chunks</span>
        <span>
          {state && state.logicalTb > 0
            ? `${n(state.logicalTb)} TB in ${n(state.rawTb)} TB raw`
            : "under 1 TB"}
        </span>
      </div>
      <div className="stat">
        <span>fragments moved by the rebalance</span>
        <span>{moved ? n(state!.fragmentsMoved) : "—"}</span>
      </div>
      {state &&
        counterLines(state, rebalance).map((line) => (
          <div className="stat rb-stat" key={line.label}>
            <span>{line.label}</span>
            <span>{line.value}</span>
          </div>
        ))}
      {state?.read && (
        <>
          <div className="stat rt-stat">
            <span>data fragments touched / needed / issued</span>
            <span>
              {state.read.fragmentsTouched} / {state.read.fragmentsNeeded} /{" "}
              {state.read.fragmentsIssued}
            </span>
          </div>
          <div className="stat rt-stat">
            <span>read p99, plain → as read (× one fragment's time)</span>
            <span>
              {state.read.readP99PlainTs} → {state.read.readP99Ts}
            </span>
          </div>
          <div className="stat rt-stat">
            <span>hedge (illustrative load {Math.round(state.read.nodeLoad * 100)}%)</span>
            <span>{state.read.hedgeChoice}</span>
          </div>
        </>
      )}
      <div className="stat hero-zero">
        <span>keys changed</span>
        <span>{state ? state.keysChanged : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0 s"}</span>
      </div>
      {keys.length > 0 && (
        <table className="cmp-table key-table">
          <thead>
            <tr>
              <th>key</th>
              <th title="slashes in the key">/</th>
              <th title="partition of the object table">part.</th>
              <th title="lookups in the flat table">flat</th>
              <th title="lookups in a directory tree">tree</th>
            </tr>
          </thead>
          <tbody>
            {keys.map((row) => (
              <tr
                key={row.key}
                className={row.key === traceKey ? "cmp-live" : undefined}
                title={row.key}
              >
                <td>{row.key}</td>
                <td>{row.slashes}</td>
                <td>{row.partition}</td>
                <td className="cmp-ours">{row.flatLookups}</td>
                <td>{row.treeLookups}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mini formula">
        Requests to list = objects ÷ 1,000, rounded up. Requests to search
        = matches ÷ 1,000, rounded up. Raw space × 12 = data × 16 once a
        chunk is erasure coded 12+4.
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The depth of 1 and the 0 directories are measured: the backend
        builds the key table from the sample keys above and counts its
        levels, then builds a directory tree from the same names. The
        table's columns are slashes in the key, its partition, lookups in
        the flat table, and lookups in that tree. Object size and count, node counts, 128 partitions,
        the 42,000 matches, the rebalance rate and all timings are
        illustrative. The mechanism
        (128 MB chunks, three copies then 12+4, a partitioned object
        table, a journal entry before the acknowledgement) is the one
        Dell documents.
      </div>
    </div>
  );
}

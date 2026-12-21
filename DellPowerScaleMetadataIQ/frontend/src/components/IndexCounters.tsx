import type { ClusterLedger, IndexPhase, IndexState } from "../types";

const PHASE_LABEL: Record<IndexPhase, string> = {
  unindexed: "no index yet",
  configure: "configuring",
  snapshot: "first snapshot",
  baseline: "first full build",
  cycle: "scheduled cycle",
  drift: "between cycles",
  query: "question asked",
  answer: "answer returned",
  steady: "steady state",
  whole: "before the failure",
  "host-lost": "disk lost",
  fallback: "question asked",
  recover: "recovering the index",
  back: "index back",
  "caught-up": "caught up",
  burst: "bulk change",
  "long-cycle": "long cycle starts",
  "others-land": "two clusters landed",
  skipped: "ticks skipped",
  stale: "question asked",
  landed: "long cycle landed",
  "catch-up": "catch-up cycle",
  recovered: "normal age again",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(min: number): string {
  if (min < 60) return `t+${min} min`;
  return `t+${Math.floor(min / 60)} h ${min % 60} min`;
}

export function IndexCounters({
  state,
  clusters,
  schedule,
  stepIndex,
  stepCount,
}: {
  state: IndexState | null;
  clusters: ClusterLedger[];
  schedule: string;
  stepIndex: number;
  stepCount: number;
}) {
  const hasIndex = !!state && state.indexAgeMinutes !== null;
  const asked = !!state && state.treeWalkAvoidedDirsK > 0;
  const answered = !!state && state.docsMatchedK > 0;
  // An index-lost scenario: the walk is real while the index is empty.
  const lossRun = state?.indexCopies !== undefined;
  // The bulk permission change: each cluster's part has its own age.
  const burstRun = state?.parts !== undefined;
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
        <span>directories walked by the query</span>
        <span>{state ? n(state.directoriesWalkedByQuery) : "0"}</span>
      </div>
      <div className="stat">
        <span>directories a tree walk would open</span>
        <span>{asked ? `${n(state!.treeWalkAvoidedDirsK)} K` : "—"}</span>
      </div>
      <div className="stat hero-zero">
        <span>{burstRun ? "index age, oldest part" : "index age"}</span>
        <span>
          {hasIndex ? `${n(state!.indexAgeMinutes!)} min` : lossRun ? "no index" : "no index yet"}
        </span>
      </div>
      <div className="stat">
        <span>{burstRun ? "rate × age, summed over the clusters" : "changes not yet in the index"}</span>
        <span>{hasIndex ? `${n(state!.changesNotInIndexK)} K` : "—"}</span>
      </div>
      {burstRun && (
        <>
          <div className="stat hero-zero">
            <span>entries that differ from the index</span>
            <span className="unique-unseen">{n(state!.uniqueChangesNotInIndexK ?? 0)} K</span>
          </div>
          <div className="stat">
            <span>ticks that found the job busy</span>
            <span className="skipped-ticks">{state!.skippedTicks ?? 0}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>entries on the clusters</span>
        <span>{state ? `${n(state.entriesOnClustersK)} K` : "—"}</span>
      </div>
      <div className="stat">
        <span>documents in the index</span>
        <span>{state ? `${n(state.docsInIndexK)} K` : "0 K"}</span>
      </div>
      {lossRun && (
        <div className="stat">
          <span>copies of the index</span>
          <span className="index-copies">{state!.indexCopies}</span>
        </div>
      )}
      <div className="stat">
        <span>clusters in the index</span>
        <span>{state ? `${state.clustersIndexed} of 3` : "—"}</span>
      </div>
      <div className="stat">
        <span>changelist this cycle</span>
        <span>
          {state && state.changelistEntriesK > 0
            ? `${n(state.changelistEntriesK)} K entries`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>batches sent so far</span>
        <span>{state ? n(state.batchesSent) : "0"}</span>
      </div>
      <div className="stat">
        <span>full passes over a cluster</span>
        <span>{state ? state.clusterFullPasses : 0}</span>
      </div>
      <div className="stat">
        <span>snapshots held</span>
        <span>{state ? state.snapshotsHeld : 0}</span>
      </div>
      <div className="stat">
        <span>documents matched</span>
        <span>{answered ? `${n(state!.docsMatchedK)} K` : "—"}</span>
      </div>
      <div className="stat">
        <span>index response time</span>
        <span>{answered ? `${n(state!.queryMs)} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>schedule</span>
        <span>{schedule || "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedMinutes) : "t+0 min"}</span>
      </div>
      {clusters.length > 0 && (
        <table className="cmp-table">
          <thead>
            <tr>
              <th>cluster</th>
              <th>entries, K</th>
              <th>dirs, K</th>
              <th>first build</th>
              <th>batches</th>
            </tr>
          </thead>
          <tbody>
            {clusters.map((row) => (
              <tr
                key={row.id}
                className={
                  active.has(row.namespaceRegionId) ? "cmp-live" : undefined
                }
                title={`${row.site}: ${row.workload}. Path ${row.path}. ${row.changesPerMinuteK} K changes a minute.`}
              >
                <td>{row.name}</td>
                <td>{n(row.entriesK)}</td>
                <td>{n(row.dirsK)}</td>
                <td className="cmp-ours">{n(row.baselineMinutes)} min</td>
                <td>{n(row.baselineBatches)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mini formula">
        Index age = now − the time of the snapshot the index reflects. It
        is at least one cycle long, so it is never 0. Changes not in the
        index = change rate × index age.
        {burstRun &&
          " That product counts change events. The line under it counts distinct entries: repeated edits to one file count once, and a bulk change counts every entry it touched."}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {lossRun
          ? "The walk is counted the same way as in the main trace: 0 while the index can answer, and every directory on the three clusters while it is empty."
          : "The 0 is computed: the backend follows the question's path on the map and counts the directories of every cluster it reaches, which is none."}{" "}
        Cluster sizes, change rates, the export rate and all
        timings are illustrative; Dell publishes no throughput or
        freshness figure for MetadataIQ. The mechanism (snapshot,
        changelist, batches of up to 2,048) is the one Dell documents.
      </div>
    </div>
  );
}

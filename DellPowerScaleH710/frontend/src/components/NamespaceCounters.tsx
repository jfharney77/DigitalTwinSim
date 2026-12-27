import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { FilePhase, FileState, Limiter, Pool } from "../types";

const PHASE_LABEL: Record<FilePhase, string> = {
  ingest: "written to flash",
  "age-flash": "cooling on flash",
  "policy-h": "moved to the H710 pool",
  "age-hybrid": "idle on the H710 pool",
  "policy-a": "moved to the A310 pool",
  recall: "read in place",
  steady: "moved back, same path",
};

// The same phases, where the atime-off run tells a different story.
const TRACKING_OFF_LABEL: Partial<Record<FilePhase, string>> = {
  "age-hybrid": "read daily on the H710 pool",
  recall: "still read daily on the A310 pool",
  steady: "left on the A310 pool",
};

const LIMITER: Record<Limiter, string> = {
  disk: "the disks",
  cpu: "the processors",
  network: "the network ports",
};

const fmt = (v: number) => v.toLocaleString("en-US");

export function NamespaceCounters({
  state,
  trace,
  viz,
  pools,
  stepIndex,
  stepCount,
  level,
}: {
  state: FileState | null;
  trace: FileState[];
  viz: Viz | null;
  pools: Pool[];
  stepIndex: number;
  stepCount: number;
  level: number;
}) {
  const pool = pools.find((p) => p.id === state?.filePool) ?? null;
  const recorded = state?.recordedDaysSinceAccess;
  const trackingOff = recorded !== undefined;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? ((trackingOff ? TRACKING_OFF_LABEL[state.phase] : undefined) ??
              PHASE_LABEL[state.phase])
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>day</span>
        <span>{state ? state.elapsedDays : "—"}</span>
      </div>
      <div className="stat">
        <span>path</span>
        <span className="file-path">{state ? state.filePath : "—"}</span>
      </div>
      <div className="stat">
        <span>node pool</span>
        <span>{pool ? `${pool.name} (${pool.platform})` : "—"}</span>
      </div>
      <div className="stat">
        <span>policy moves</span>
        <span>{state ? state.movesDone : "—"}</span>
      </div>
      <div className="stat">
        <span>reads per day</span>
        <span>{state ? state.readsPerDay : "—"}</span>
      </div>
      {trackingOff ? (
        <>
          <div className="stat">
            <span>days since last read, true</span>
            <span>{state?.trueDaysSinceAccess}</span>
          </div>
          <div className="stat">
            <span>days since last read, recorded</span>
            <span className="recorded-days">{recorded}</span>
          </div>
        </>
      ) : (
        <div className="stat">
          <span>days since last read</span>
          <span>{state ? state.daysSinceAccess : "—"}</span>
        </div>
      )}
      <div className="stat">
        <span>read ceiling (illustrative)</span>
        <span style={{ color: "var(--accent)", fontWeight: 700 }}>
          {state ? `${fmt(state.readMbps)} MB/s` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>limited by</span>
        <span style={{ color: "var(--accent)", fontWeight: 700 }}>
          {state ? LIMITER[state.readLimiter] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>disk / processor / network ceiling</span>
        <span>
          {state
            ? `${fmt(state.diskCeilingMbps)} / ${fmt(state.cpuCeilingMbps)} / ${fmt(state.networkCeilingMbps)}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>time to read the whole file</span>
        <span>{state ? `${state.readSeconds} s` : "—"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {trackingOff ? (
          <>
            Compare the two "days since last read" rows. The policy is given
            the recorded one. At the move to the A310 pool the file has been
            read today, and the cluster's record says it has not been read
            since it was written. That the record stays at creation is an
            assumption of this twin. Speeds are illustrative.
          </>
        ) : level <= 2 ? (
          <>
            Two rows carry the lesson. The path row never changes, however
            often the node pool row does: a path says where a file is in the
            tree of folders, and a node pool is only a group of storage
            computers. The limited by row changes when the file reaches the
            A310 pool. The disks there are the same as the H710 pool's, and
            the processor in each node is half the size, so the processors
            become the limit. Every speed here is illustrative. Dell
            publishes none for these products.
          </>
        ) : (
          <>
            Path changes is the hero number: it holds at 0 while policy moves
            climbs to 3, where a separate system per tier would have changed
            the path each time. Watch limited by at the move to the A310
            pool: the disk ceiling is unchanged and the processor ceiling
            halves, so the binding ceiling flips. All rates are illustrative
            constants; neither Dell page gives a throughput figure.
          </>
        )}
      </div>
    </div>
  );
}

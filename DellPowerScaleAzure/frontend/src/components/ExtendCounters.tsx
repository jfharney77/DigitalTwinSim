import type { Arithmetic, ExtendPhase, ExtendState, FailoverPhase, FailoverState } from "../types";

const PHASE_LABEL: Record<ExtendPhase | FailoverPhase, string> = {
  onprem: "on-premises only",
  deploy: "cloud nodes deploying",
  form: "OneFS forming a cluster",
  serve: "protocols up in Azure",
  pair: "SyncIQ policy created",
  replicate: "first full sync",
  incremental: "incremental sync",
  attach: "cloud compute attached",
  steady: "steady, nightly sync",
  fail: "site down",
  allow_writes: "failing over",
  azure_work: "working in Azure",
  return: "preparing to go home",
  reverse_sync: "copying home",
  quiesce: "writes paused",
  home: "writes back home",
};

const writers = (s: FailoverState) =>
  s.sourceWritable ? "home cluster" : s.targetWritable ? "Azure" : "nobody";

// Minutes as "t+1 d 7 h 15 min" — the trace spans three days.
export function formatElapsed(min: number): string {
  const d = Math.floor(min / 1440);
  const h = Math.floor((min % 1440) / 60);
  const m = min % 60;
  const parts = [];
  if (d) parts.push(`${d} d`);
  if (h) parts.push(`${h} h`);
  if (m || parts.length === 0) parts.push(`${m} min`);
  return `t+${parts.join(" ")}`;
}

export function ExtendCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
  level,
}: {
  state: ExtendState | FailoverState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
  level: number;
}) {
  const hero = { color: "var(--accent)", fontWeight: 700 } as const;
  const formed = state !== null && state.namespaces > 0;
  const failover = state !== null && "writableSides" in state ? state : null;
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
      {failover && (
        <>
          <div className="stat">
            <span>who can write</span>
            <span style={hero}>{writers(failover)}</span>
          </div>
          <div className="stat">
            <span>to send home</span>
            <span>{failover.returnedTb.toFixed(2)} TB</span>
          </div>
          <div className="stat">
            <span>egress charge</span>
            <span>{failover.egressUsd.toLocaleString("en-US", { maximumFractionDigits: 0 })} USD</span>
          </div>
        </>
      )}
      {/* The numbers that exist to be zero, and the one that exists to be 1. */}
      <div className="stat">
        <span>format conversions</span>
        <span style={hero}>{state ? state.formatConversions : "—"}</span>
      </div>
      <div className="stat">
        <span>application changes</span>
        <span style={hero}>{state ? state.applicationChanges : "—"}</span>
      </div>
      <div className="stat">
        <span>Dell hardware in Azure</span>
        <span style={hero}>{state ? state.dellHardwareInAzure : "—"}</span>
      </div>
      <div className="stat">
        <span>namespaces in Azure</span>
        <span style={hero}>
          {!state
            ? "—"
            : formed
              ? `${state.namespaces} — the same /ifs`
              : "— until the cluster forms"}
        </span>
      </div>
      <div className="stat">
        <span>cloud nodes</span>
        <span>
          {state ? state.cloudNodes : 0}
          {arithmetic ? ` (limit ${arithmetic.maxCloudNodes})` : ""}
        </span>
      </div>
      <div className="stat">
        <span>raw capacity in Azure</span>
        <span>{state ? `${state.rawCapacityTib} TiB` : "0 TiB"}</span>
      </div>
      <div className="stat">
        <span>replicated</span>
        <span>{state ? `${state.replicatedPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>sent over the link</span>
        <span>{state ? `${state.transferredTb.toFixed(2)} TB` : "0 TB"}</span>
      </div>
      <div className="stat">
        <span>link rate</span>
        <span>
          {state && state.linkGbps > 0
            ? `${state.linkGbps} Gb/s for ${state.transferMinutes} min`
            : "idle"}
        </span>
      </div>
      <div className="stat">
        <span>Azure copy</span>
        <span>
          {!state || state.replicatedPercent === 0
            ? "—"
            : state.targetWritable
              ? "writable"
              : "read-only"}
        </span>
      </div>
      <div className="stat">
        <span>{failover ? "since the failure" : "elapsed (illustrative)"}</span>
        <span>{state ? formatElapsed(state.elapsedMinutes) : "t+0 min"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {failover ? (
          "The clock counts only the work in Azure and the copy home. Deciding to fail over, redirecting people and buying new hardware take time that is not counted."
        ) : level <= 2 ? (
          <>
            The three rows that read 0 are the point of this product. Moving
            data to a cloud usually means changing it into another form
            (a format conversion) and editing the programs that use it (an
            application change). Here both stay at 0, and so does the count
            of Dell machines shipped to the cloud, because the cloud cluster
            runs the same software, OneFS, on rented computers. A namespace
            is one shared file system; that row turns to 1 when the cloud
            cluster forms and never rises. The rows about the link show the
            cost: every byte crosses one network line, so the first copy
            takes{" "}
            {arithmetic ? `${arithmetic.fullSyncHours} hours` : "many hours"}.
            The cloud copy can be read but not changed while the copying
            rule is in force. Figures are examples chosen to show the shape.
          </>
        ) : (
          <>
            The three zero rows are the product claim: no format conversion,
            no application change, and no Dell hardware in Azure, on every
            step. The namespace row goes to 1 when OneFS forms the cloud
            cluster and stays there. The link rows are the cost. Transferred
            terabytes are always link rate × transfer minutes
            {arithmetic
              ? ` (${arithmetic.effectiveGbps} Gb/s of a ${arithmetic.linkGbps} Gb/s circuit, so ${arithmetic.datasetTb} TB takes ${arithmetic.fullSyncHours} h)`
              : ""}
            , and the link is idle whenever no sync runs, including while
            cloud GPUs read. The Azure copy is a read-only SyncIQ target
            throughout. Dataset, link and disk figures are illustrative; the
            node limit is Dell&apos;s.
          </>
        )}
      </div>
    </div>
  );
}

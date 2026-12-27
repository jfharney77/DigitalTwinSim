import type { Arithmetic, PlacementPhase, PlacementState, Policy } from "../types";

const PHASE_LABEL: Record<PlacementPhase, string> = {
  standby: "standby power only",
  post: "processors out of reset",
  train: "memory training",
  boot: "operating system up",
  load: "loading, interleaved",
  interleaved: "queries, interleaved",
  reload: "reloading, NUMA-aware",
  "numa-aware": "queries, NUMA-aware",
  service: "one socket offline",
  restored: "four sockets again",
};

const POLICY_LABEL: Record<Policy, string> = {
  none: "nothing loaded",
  interleaved: "interleaved",
  "numa-aware": "NUMA-aware",
};

// Whole terabytes read as "12 TB"; anything else keeps one decimal.
function tb(gb: number): string {
  const t = gb / 1024;
  return `${Number.isInteger(t) ? t : t.toFixed(1)} TB`;
}

export function PlacementCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: PlacementState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  const a = arithmetic;
  const q = s?.querying ?? false;
  return (
    <div className="an-panel">
      <h2>Counters</h2>
      <div className="stat">
        <span>phase</span>
        <span>{s ? PHASE_LABEL[s.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>placement</span>
        <span>{s ? POLICY_LABEL[s.policy] : "—"}</span>
      </div>
      <div className="stat">
        <span>local share of accesses</span>
        <span>{s && q ? `${s.localPer10k / 100}%` : "no queries"}</span>
      </div>
      <div className="stat">
        <span>average access latency</span>
        <span>{s && q ? `${s.latencyMultiple} × local` : "no queries"}</span>
      </div>
      <div className="stat">
        <span>bandwidth per socket</span>
        <span>
          {s && q
            ? `${s.bandwidthPerSocketGbs} GB/s, ${s.bandwidthLimiter}-bound`
            : "no queries"}
        </span>
      </div>
      <div className="stat">
        <span>sockets online</span>
        <span>{s && a ? `${s.socketsOnline} / ${a.sockets}` : "—"}</span>
      </div>
      <div className="stat">
        <span>cores online</span>
        <span>{s ? s.coresOnline : "—"}</span>
      </div>
      <div className="stat">
        <span>DIMMs trained</span>
        <span>{s && a ? `${s.dimmsTrained} / ${a.dimmSlots}` : "—"}</span>
      </div>
      <div className="stat">
        <span>memory online</span>
        <span>
          {s ? `${tb(s.memoryOnlineGb)} of ${tb(s.memoryInstalledGb)}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>database in memory</span>
        <span>{s ? `${tb(s.memoryUsedGb)} of ${tb(s.databaseGb)}` : "—"}</span>
      </div>
      <div className="stat">
        <span>memory free</span>
        <span>{s ? tb(s.memoryFreeGb) : "—"}</span>
      </div>
      <div className="stat">
        <span>database on each node</span>
        <span>{s ? s.nodeUsedGb.map((g) => tb(g).replace(" TB", "")).join(" · ") + " TB" : "—"}</span>
      </div>
      {a && (
        <div className="mini" style={{ marginTop: 8 }}>
          The sums: {a.dimmSlots} slots over {a.sockets} sockets is{" "}
          {a.dimmsPerSocket} per socket, on {a.channelsPerSocket} channels,{" "}
          {a.dimmsPerChannel} per channel (derived). {tb(a.memoryTotalGb)} is{" "}
          {tb(a.memoryPerSocketGb)} per socket and {a.dimmGb} GB per DIMM
          (derived). With {a.dimmsPerChannel} DIMMs per channel the memory
          runs at {a.speedTwoPerChannelMts} MT/s (Intel), so a socket&apos;s
          channels carry at most {a.channelsPerSocket} ×{" "}
          {a.speedTwoPerChannelMts} × 8 bytes = {a.peakGbsPerSocket} GB/s
          (derived); one per channel at {a.speedOnePerChannelMts} MT/s would
          give {a.peakGbsPerSocketOnePerChannel}.
        </div>
      )}
      {a && (
        <div className="mini" style={{ marginTop: 8 }}>
          Illustrative, not Dell&apos;s or Intel&apos;s: a remote access costs{" "}
          {a.remoteLatencyRatio} local ones, a pair of sockets passes{" "}
          {a.linkCapacityGbs} GB/s each way, and {a.sharedPercent}% of a
          thread&apos;s accesses touch shared data. Interleaved that gives{" "}
          {a.interleavedLocalPercent}% local, {a.interleavedLatencyMultiple} ×
          and {a.interleavedBandwidthGbs} GB/s; NUMA-aware,{" "}
          {a.awareLocalPercent}% local, {a.awareLatencyMultiple} × and{" "}
          {a.awareBandwidthGbs} GB/s. Socket, slot and capacity figures are
          Dell&apos;s. No wattage, duration or price is stated, because none
          is published.
        </div>
      )}
    </div>
  );
}

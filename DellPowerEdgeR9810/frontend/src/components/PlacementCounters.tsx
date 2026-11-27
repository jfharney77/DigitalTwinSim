import type { PlacementPhase, PlacementState } from "../types";

const PHASE_LABEL: Record<PlacementPhase, string> = {
  off: "off — no AC",
  standby: "standby power only",
  poweron: "main rails up",
  train: "training memory",
  enumerate: "enumerating PCIe",
  topology: "describing the machine",
  boot: "operating system booting",
  place: "placing the workload",
  run: "workload running",
  steady: "steady state, threads migrating",
};

const fmt = (n: number) => n.toLocaleString("en-US");

export function PlacementCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PlacementState | null;
  stepIndex: number;
  stepCount: number;
}) {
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
      <div className="stat">
        <span>cross-socket accesses</span>
        <span>{state ? `${fmt(state.crossSocketAccessesM)} M/s` : "0 M/s"}</span>
      </div>
      <div className="stat">
        <span>same workload on two sockets</span>
        <span>
          {state
            ? `${fmt(state.cfCrossSocketAccessesM)} M/s (${state.cfCrossSocketPercent}%)`
            : "0 M/s"}
        </span>
      </div>
      <div className="stat">
        <span>memory accesses</span>
        <span>{state ? `${fmt(state.memoryAccessesM)} M/s` : "0 M/s"}</span>
      </div>
      <div className="stat">
        <span>sockets online</span>
        <span>{state ? `${state.socketsOnline} of 1` : "0 of 1"}</span>
      </div>
      <div className="stat">
        <span>inter-socket links</span>
        <span>
          {state ? `${state.interSocketLinks} (two sockets: ${state.cfInterSocketLinks})` : "0"}
        </span>
      </div>
      <div className="stat">
        <span>NUMA nodes</span>
        <span>
          {state ? `${state.numaNodes} (two sockets: ${state.cfNumaNodes})` : "0"}
        </span>
      </div>
      <div className="stat">
        <span>memory channels trained</span>
        <span>{state ? `${state.channelsTrained} / 16` : "0 / 16"}</span>
      </div>
      <div className="stat">
        <span>cores online</span>
        <span>{state ? fmt(state.coresOnline) : "0"}</span>
      </div>
      <div className="stat">
        <span>workload placed</span>
        <span>
          {state
            ? `${state.threadsPlaced} threads, ${state.memoryAllocatedGb} GB`
            : "0 threads, 0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>server draw</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Cross-socket accesses are memory accesses whose thread and page sit
        on different sockets, in millions per second. The figure is computed
        by a placement model that is given only a socket count: one for this
        server, two for the comparison line. Dell states the socket count,
        192 cores and the memory speed; Intel has described sixteen channels.
        The workload, access rate, watts, memory fitted and timings are
        illustrative, and the server is not on sale until 2027 by
        Dell&apos;s account, so nothing here is measured.
      </div>
    </div>
  );
}

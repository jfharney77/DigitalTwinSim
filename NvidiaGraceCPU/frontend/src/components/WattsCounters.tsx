import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { WattsPhase, WattsState } from "../types";

const PHASE_LABEL: Record<WattsPhase, string> = {
  empty: "empty rack",
  seat: "first node racked, off",
  standby: "standby power only",
  poweron: "main rails up, idle",
  load: "one node at full load",
  fill: "rack filled to the budget",
  budget: "one more node refused",
  fault: "memory fault, node drained",
  swap: "module being replaced",
  steady: "rack back at full count",
  serving: "full rack at load",
  absorbed: "fault absorbed, nothing replaced",
  drained: "fault not absorbed, node drained",
  restored: "new module, back at load",
};

const fmt = (n: number) => n.toLocaleString("en-US");

function clock(seconds: number): string {
  if (seconds < 3600) return `t+${Math.round(seconds / 60)} min`;
  const h = Math.floor(seconds / 3600);
  const m = Math.round((seconds % 3600) / 60);
  return `t+${h} h ${m} min`;
}

export function WattsCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  heroCaption,
}: {
  state: WattsState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  heroCaption?: string;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      {heroCaption && <p className="mini hero-caption">{heroCaption}</p>}
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>memory upgradable in the field</span>
        <span>
          {state
            ? `${fmt(state.memoryUpgradableGb)} GB (with DIMMs: ${fmt(state.cfMemoryUpgradableGb)} GB)`
            : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>nodes within the budget</span>
        <span>
          {state
            ? `${state.nodesWithinBudget} (with DIMMs: ${state.cfNodesWithinBudget})`
            : "0"}
        </span>
      </div>
      <div className="stat">
        <span>cores within the budget</span>
        <span>
          {state
            ? `${fmt(state.coresWithinBudget)} (with DIMMs: ${fmt(state.cfCoresWithinBudget)})`
            : "0"}
        </span>
      </div>
      <div className="stat">
        <span>node ledger: cores + memory + rest</span>
        <span>
          {state
            ? `${state.coresWatts} + ${state.memoryWatts} + ${state.restWatts} = ${state.nodeWatts} W`
            : "0 W"}
        </span>
      </div>
      <div className="stat">
        <span>same node with DIMMs</span>
        <span>
          {state
            ? `${state.cfMemoryWatts} W memory, ${state.cfNodeWatts} W node`
            : "0 W"}
        </span>
      </div>
      <div className="stat">
        <span>memory on the module</span>
        <span>
          {state
            ? `${state.memoryOnModuleGb} GB, ${fmt(state.memoryBandwidthGbps)} GB/s online`
            : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>rack draw / budget</span>
        <span>
          {state
            ? `${fmt(state.rackWatts)} / ${fmt(state.budgetWatts)} W`
            : "0 W"}
        </span>
      </div>
      <div className="stat">
        <span>nodes at load / racked</span>
        <span>{state ? `${state.nodesOnline} / ${state.nodesRacked}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>replaced to cure a memory fault</span>
        <span>
          {state
            ? `${state.memoryReplacedGb} GB + ${state.coresReplacedWithMemory} cores (with DIMMs: ${state.cfMemoryReplacedGb} GB + ${state.cfCoresReplacedWithMemory})`
            : "0"}
        </span>
      </div>
      <div className="stat">
        <span>node out of service</span>
        <span>
          {state
            ? `${state.serviceMinutes} min (with DIMMs: ${state.cfServiceMinutes} min)`
            : "0 min"}
        </span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? clock(state.elapsedSeconds) : "t+0 min"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        DIMM slots and upgradable memory are computed by a memory model that
        is given only a slot count and a power cost per GB/s: none and 32 mW
        for this module, twenty and 160 mW for the comparison. The 500 W
        module, 16 W per 500 GB/s and the one-fifth ratio against DDR5 are
        NVIDIA&apos;s figures and claim. The rack budget, the 100 W for the
        rest of the node, the idle watts, the DIMM sizes, the fault and the
        service times are illustrative, so the node counts are too.
      </div>
    </div>
  );
}

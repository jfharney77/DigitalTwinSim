import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { InstancePhase, RunState, SlicePhase, SliceState } from "../types";

const PHASE_LABEL: Record<SlicePhase, string> = {
  whole: "one GPU, MIG off",
  enable: "MIG mode on, nothing created",
  partition: "creating GPU instances",
  running: "four tenants running",
  saturate: "instance 2 saturated",
  fault: "instance 2 faulted",
  recover: "instance 2 restarting",
  steady: "four instances again",
  serving: "four tenants running",
  uncontained: "uncontained error in instance 2",
  reset: "GPU reset, all four stopped",
  restored: "four tenants again",
  full: "all four busy, at the power cap",
  capped: "clock lowered by the power cap",
  moved: "hot job moved to another GPU",
  derated: "lower rate, under the cap",
};

const INSTANCE_LABEL: Record<InstancePhase, string> = {
  none: "not created",
  created: "idle",
  running: "running",
  saturated: "FULL",
  faulted: "FAULT",
  reset: "RESET",
};

// A lab run's partition and demand are the reader's, so its phase names
// name no instance and no count.
const RUN_PHASE_LABEL: Partial<Record<SlicePhase, string>> = {
  partition: "creating your partition",
  running: "tenants running",
  fault: "busiest tenant faulted",
  recover: "faulted tenant restarting",
  steady: "serving again",
};

const PROFILE = ["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"];

export function SliceCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  labRun = false,
}: {
  // True while the trace is a reader's lab scenario, not the fixed one.
  labRun?: boolean;
  state: (SliceState & Partial<Pick<RunState, "instanceProfiles" | "outOfMemory" | "memoryNeedGb" | "actor">>) | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? ((labRun ? RUN_PHASE_LABEL[state.phase] : undefined) ?? PHASE_LABEL[state.phase])
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat hero-stat">
        <span>idle capacity stranded</span>
        <span>{state ? `${state.idleCapacityStrandedPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>same demand, time-slicing</span>
        <span>
          {state ? `${state.cfIdleCapacityStrandedPercent}% stranded` : "0% stranded"}
        </span>
      </div>
      <div className="stat">
        <span>memory slices assigned</span>
        <span>
          {state
            ? `${state.memorySlicesAllocated} + ${state.memorySlicesFree} free = 8`
            : "0 + 8 free = 8"}
        </span>
      </div>
      <div className="stat">
        <span>SM slices assigned</span>
        <span>
          {state
            ? `${state.smSlicesAllocated} + ${state.smSlicesFree} free = 7`
            : "0 + 7 free = 7"}
        </span>
      </div>
      <div className="stat">
        <span>instance memory (nominal)</span>
        <span>
          {state
            ? `${state.instanceMemoryGb.join(" + ")} = ${state.memoryGbAllocated} GB`
            : "0 GB"}
        </span>
      </div>
      {[0, 1, 2, 3].map((i) => (
        <div className="stat" key={i}>
          <span>
            instance {i + 1} · {(state?.instanceProfiles ? state.instanceProfiles[i] : PROFILE[i]) || "none"}
          </span>
          <span>
            {state
              ? state.instancePhases[i] === "none"
                ? "not created"
                : state.outOfMemory?.[i]
                  ? `out of memory: needs ${state.memoryNeedGb?.[i]} GB of ${state.instanceMemoryGb[i]} · 0 of ${state.demandUnits[i]} asked · turns: ${state.cfDeliveredUnits[i]}`
                  : `${INSTANCE_LABEL[state.instancePhases[i]]} · ${state.deliveredUnits[i]} of ${state.demandUnits[i]} asked${
                      state.lostUnits?.[i] ? ` · ${state.lostUnits[i]} lost to power` : ""
                    } · turns: ${state.cfDeliveredUnits[i]}`
              : "not created"}
          </span>
        </div>
      ))}
      <div className="stat">
        <span>work delivered (MIG / taking turns)</span>
        <span>
          {state ? `${state.deliveredTotal} / ${state.cfDeliveredTotal} of 700` : "0 / 0 of 700"}
        </span>
      </div>
      <div className="stat">
        <span>GPU power (one budget, illustrative)</span>
        <span>
          {state
            ? state.powerCapWatts
              ? `${state.gpuWatts} of ${state.powerCapWatts} W cap`
              : `${state.gpuWatts} W`
            : "0 W"}
        </span>
      </div>
      {state?.clockFactor !== undefined && (
        <>
          <div className="stat hero-stat clock-stat">
            <span>clock, share of full (estimate)</span>
            <span>{state.clockFactor}</span>
          </div>
          <div className="stat">
            <span>work wants / cap leaves, above idle</span>
            <span>
              {state.dynamicWattsDemanded} / {state.dynamicWattsAvailable} W
            </span>
          </div>
          <div className="stat">
            <span>neighbours reached through</span>
            <span>{state.disturbedBy === "power" ? "the shared power cap" : "nothing"}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Neighbours disturbed exists to be zero. It counts tenants other than
        {labRun ? " the one that faults " : " instance 2 "}that deliver less than they asked for and less than their
        own instance holds, and it is computed from the deliveries on each
        step. The line under it is the same count for the same demand under
        time-slicing, where each process gets an equal turn on the whole GPU
        and nothing isolates a fault. Idle capacity stranded is the price:
        capacity idle in one instance while another queues. Work is counted
        in units of one hundredth of an SM slice, 700 for the GPU. The slice
        arithmetic is NVIDIA's profile table; demands, watts and timings are
        illustrative, and treating a time-sliced fault as stopping every
        process is this twin's reading of "no fault isolation".
      </div>
    </div>
  );
}

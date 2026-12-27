import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { ModePhase, ModeState } from "../types";

const PHASE_LABEL: Record<ModePhase, string> = {
  off: "unpowered",
  boot: "booting into the stored mode",
  load: "loading the model",
  low: "generating, 15 W mode",
  switch: "switching mode",
  high: "generating, 25 W mode",
  steady: "25 W mode, thermal steady state",
  restore: "back in the 15 W mode",
  attempt: "load refused, 15 W mode",
  retry: "load refused, 25 W mode",
  fallback: "a model that fits, 25 W mode",
  "fan-stop": "25 W mode, the fan has stopped",
  climb: "25 W mode, heating with no fan",
  trip: "25 W mode, throttled at the trip point",
  retreat: "15 W mode, no fan",
};

function w(watts: number): string {
  return `${watts.toFixed(1)} W`;
}

function mhz(value: number): string {
  return `${value.toLocaleString("en-US")} MHz`;
}

export function PowerCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  failing = false,
  memoryRows = failing,
  note = "",
}: {
  state: ModeState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  // True on the failure scenario: the memory ledger's request rows lead.
  failing?: boolean;
  // The memory-ledger rows belong to the model-does-not-fit scenario.
  memoryRows?: boolean;
  // The scenario's leveled note (backend/app/scenarios.py).
  note?: string;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      {memoryRows && (
        <>
          <div className="stat">
            <span>model</span>
            <span>{state && state.modelName ? state.modelName : "none yet"}</span>
          </div>
          <div className="stat">
            <span>memory requested · pool</span>
            <span className="hero">
              {state && state.memoryRequestedGb > 0
                ? `${state.memoryRequestedGb.toFixed(1)} of ${state.memoryTotalGb.toFixed(0)} GB`
                : `nothing of ${state ? state.memoryTotalGb.toFixed(0) : "—"} GB`}
            </span>
          </div>
          <div className="stat">
            <span>memory short</span>
            <span className={state && state.memoryShortGb > 0 ? "stat-bad" : ""}>
              {state ? `${state.memoryShortGb.toFixed(1)} GB` : "—"}
            </span>
          </div>
          <div className="stat">
            <span>loads refused</span>
            <span>{state ? state.loadsRefused : 0}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>settings changed since boot</span>
        <span>{state ? state.settingsChanged : 0}</span>
      </div>
      <div className="stat">
        <span>power mode</span>
        <span className="hero">
          {state ? `${state.powerMode} (nvpmodel -m ${state.nvpmodelId})` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>mode budget · module draw</span>
        <span>
          {state ? `${w(state.modeBudgetWatts)} · ${w(state.moduleWatts)}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>headroom</span>
        <span>{state ? w(state.headroomWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>GPU clock cap</span>
        <span>{state ? mhz(state.gpuMaxMhz) : "—"}</span>
      </div>
      <div className="stat">
        <span>memory clock cap</span>
        <span>{state ? mhz(state.memoryMaxMhz) : "—"}</span>
      </div>
      <div className="stat">
        <span>CPU clock cap · cores online</span>
        <span>
          {state ? `${mhz(state.cpuMaxMhz)} · ${state.cpuCoresOnline}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>generation rate</span>
        <span className="hero">
          {state && state.tokensPerSecond > 0
            ? `${state.tokensPerSecond.toFixed(1)} tokens/s`
            : "not generating"}
        </span>
      </div>
      <div className="stat">
        <span>tokens per joule</span>
        <span>
          {state && state.tokensPerJoule > 0
            ? state.tokensPerJoule.toFixed(2)
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>unified memory in use</span>
        <span>
          {state
            ? `${state.memoryUsedGb.toFixed(1)} of ${state.memoryTotalGb.toFixed(0)} GB`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>junction temperature · throttled</span>
        <span className={state && state.throttled ? "stat-bad" : ""}>
          {state
            ? `${state.junctionTempC.toFixed(1)} °C · ${state.throttled ? "yes" : "no"}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>fan</span>
        <span>{state ? `${state.fanPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>parts on the list · whole kit draw</span>
        <span>
          {state ? `${state.partsCount} · ${w(state.kitWatts)}` : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {state.cpuWatts} + {state.gpuWatts} + {state.memoryWatts} +{" "}
          {state.socWatts} = {w(state.moduleWatts)} of{" "}
          {state.modeBudgetWatts.toFixed(0)} W (CPU, GPU, memory, rest of the
          module)
        </div>
      )}
      {failing && note && (
        <div className="mini scenario-note" style={{ marginTop: 8 }}>
          {note}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Hardware changed reads zero on every step. It is computed, not fixed:
        the parts list is read from the map and compared with the list at the
        first step, and swapping a single part would make it two. Over the
        mode&rsquo;s budget is the module&rsquo;s four columns summed and
        compared with the row in force; the 25 W loads against the 15 W row
        would read 9 W over. Settings changed is the counter that is allowed
        to move. The clock caps, budgets, 8 GB and the 15 W rate are
        NVIDIA&rsquo;s; the 25 W rate is interpolated; every watt and
        temperature is illustrative.
      </div>
    </div>
  );
}

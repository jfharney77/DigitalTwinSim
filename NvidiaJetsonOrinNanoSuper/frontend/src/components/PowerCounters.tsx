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
  stepCount,
}: {
  state: ModeState | null;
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
        <span>hardware changed</span>
        <span className="hero">{state ? state.hardwareChanged : 0}</span>
      </div>
      <div className="stat">
        <span>over the mode&rsquo;s budget</span>
        <span className="hero">
          {state ? w(state.wattsOverModeBudget) : "0.0 W"}
        </span>
      </div>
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
        <span>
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

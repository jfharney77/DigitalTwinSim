import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { AssemblePhase, AssembleState } from "../types";

const PHASE_LABEL: Record<AssemblePhase, string> = {
  kit: "kit laid out",
  midplane: "seating the midplane",
  power: "mating the power board",
  compute: "mating the superchips",
  frontbays: "filling the front bays",
  test: "verifying every mate",
  insert: "inserting in the rack",
  fabric: "plugging network cables",
  run: "in service",
  fault: "module fault",
  service: "module pulled",
  returned: "back in service",
  "check-fails": "mate check fails",
  held: "held on the bench",
  reseat: "reseating the module",
  retest: "verifying every mate again",
};

const CHECK_LABEL = {
  "not-run": "not run yet",
  failed: "failed",
  passed: "passed",
} as const;

// Seconds as a reader would say them; the engine's values are whole seconds.
function fmt(seconds: number): string {
  if (seconds < 120) return `${seconds} s`;
  if (seconds < 7200) {
    const m = seconds / 60;
    return `${Number.isInteger(m) ? m : m.toFixed(1)} min`;
  }
  if (seconds < 172800) return `${(seconds / 3600).toFixed(1)} h`;
  return `${(seconds / 86400).toFixed(0)} days`;
}

function where(state: AssembleState): string {
  if (!state.trayInRack) return state.trayTested ? "bench, tested" : "bench";
  return state.trayServing ? "in the rack, serving" : "in the rack, not serving";
}

export function AssembleCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
}: {
  state: AssembleState | null;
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
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>where the tray is</span>
        <span>{state ? where(state) : "—"}</span>
      </div>
      <div className="stat">
        <span>parts seated</span>
        <span>{state ? `${state.partsSeated} / 15` : "0 / 15"}</span>
      </div>
      <div className="stat">
        <span>blind mates inside the tray</span>
        <span>{state ? `${state.internalMates} / 16` : "0 / 16"}</span>
      </div>
      {state?.mateCheck !== undefined && (
        <>
          <div className="stat">
            <span>mate check</span>
            <span className={state.mateCheck === "failed" ? "cf-bad" : ""}>
              {CHECK_LABEL[state.mateCheck]}
              {state.checksRun
                ? ` · ${state.modulesDetected} / ${state.modulesExpected} modules, ${state.matesVerified} / ${state.matesExpected} mates`
                : ""}
            </span>
          </div>
          <div className="stat">
            <span>modules not seated</span>
            <span className={state.modulesNotSeated?.length ? "cf-bad" : ""}>
              {state.modulesNotSeated?.length
                ? state.modulesNotSeated.join(", ")
                : "none"}
            </span>
          </div>
          <div className="stat">
            <span>main power to the modules</span>
            <span>{state.mainPowerApplied ? "sequenced" : "held off"}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>hoses inside the tray</span>
        <span>{state ? state.internalHosesInTray : 0}</span>
      </div>
      <div className="stat">
        <span>same modules, cabled: hoses</span>
        <span>{state ? state.cfInternalHoses : 0}</span>
      </div>
      <div className="stat">
        <span>rack mates at the tray edge</span>
        <span>{state ? `${state.edgeMates} / 4` : "0 / 4"}</span>
      </div>
      <div className="stat">
        <span>network cables on the faceplate</span>
        <span>{state ? state.faceplateCables : 0}</span>
      </div>
      <div className="stat">
        <span>hands-on assembly</span>
        <span>{state ? fmt(state.assemblySeconds) : "0 s"}</span>
      </div>
      <div className="stat">
        <span>hands-on assembly, cabled</span>
        <span>{state ? fmt(state.cfAssemblySeconds) : "0 s"}</span>
      </div>
      <div className="stat">
        <span>module swap, hands-on</span>
        <span>{state ? fmt(state.serviceSeconds) : "0 s"}</span>
      </div>
      <div className="stat">
        <span>module swap, cabled</span>
        <span>{state ? fmt(state.cfServiceSeconds) : "0 s"}</span>
      </div>
      <div className="stat">
        <span>joins disturbed by the swap</span>
        <span>
          {state
            ? `${state.matesDisturbed} mate vs ${state.cfCablesDisturbed} cables`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>clock (illustrative)</span>
        <span>{state ? fmt(state.elapsedSeconds) : "0 s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Cables inside the tray is counted from the engine's ledger of joins
        and is zero on every step; the cabled figures are the same ledger
        counted with one cable per power, data and management link. That
        model gives 38; NVIDIA's own count for the Blackwell tray is 43.
        The time constants (20 s a seat, 140 s a cable, 95 s a hose) are
        fitted so the totals land on NVIDIA's five minutes and on the
        about 100 minutes reported for the older tray at NVIDIA's launch;
        they are not measurements. Swap times, the test and the
        clock are illustrative. The faceplate cables and the rack's spine
        are real cables outside the tray.
      </div>
    </div>
  );
}

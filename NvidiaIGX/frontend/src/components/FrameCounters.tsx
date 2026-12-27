import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { FramePhase, FrameState, LedgerLine } from "../types";

const PHASE_LABEL: Record<FramePhase, string> = {
  idle: "idle, safety chain armed",
  capture: "sensor capture",
  ingest: "ingest over Ethernet",
  preprocess: "preprocessing",
  infer: "inference",
  render: "rendering the overlay",
  display: "on the display",
  hang: "AI stack hung",
  detect: "heartbeat window",
  stop: "safe stop asserted",
  safe: "torque removed",
  running: "running, run permit fresh",
  silent: "safety MCU silent",
  lapse: "run permit lapsed",
};

function Ledger({
  title,
  lines,
  phase,
  total,
}: {
  title: string;
  lines: LedgerLine[];
  phase: FramePhase | null;
  total: string;
}) {
  const sum = lines.reduce((a, l) => a + l.ms, 0);
  return (
    <>
      <div className="mini" style={{ marginTop: 10 }}>
        {title}
      </div>
      {lines.map((l) => (
        <div
          className="stat"
          key={l.id}
          style={l.phase === phase ? { fontWeight: 500 } : undefined}
        >
          <span>{l.label}</span>
          <span>{l.ms} ms</span>
        </div>
      ))}
      <div className="stat">
        <span>{total}</span>
        <span>{sum} ms</span>
      </div>
    </>
  );
}

export function FrameCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  frameLedger,
  stopLedger,
}: {
  state: FrameState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  frameLedger: LedgerLine[];
  stopLedger: LedgerLine[];
}) {
  // The failure scenario's states carry the safety MCU's own fields.
  const silentScenario = state?.smcuAlive !== undefined;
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
        <span>AI stack</span>
        <span>{state ? (state.aiPathAlive ? "running" : "hung") : "—"}</span>
      </div>
      <div className="stat">
        <span>glass to glass, this frame</span>
        <span>{state ? `${state.glassToGlassMs} ms` : "0 ms"}</span>
      </div>
      <div className="stat">
        <span>frames displayed</span>
        <span>{state ? state.framesDisplayed : 0}</span>
      </div>
      {silentScenario && state ? (
        <>
          <div className="stat">
            <span>safety MCU</span>
            <span>{state.smcuAlive ? "answering" : "silent"}</span>
          </div>
          <div className="stat">
            <span>run-permit refreshes missed</span>
            <span>{state.permitRefreshesMissed ?? 0}</span>
          </div>
          <div className="stat">
            <span>since the safety MCU went silent</span>
            <span>{state.stopLatencyMs} ms</span>
          </div>
          <div className="stat">
            <span>run permit on the stop output</span>
            <span>{state.runPermitHeld ? "held" : "lapsed: safe stop"}</span>
          </div>
        </>
      ) : (
        <>
          <div className="stat">
            <span>heartbeats missed</span>
            <span>{state ? state.heartbeatsMissed : 0}</span>
          </div>
          <div className="stat">
            <span>since the hang</span>
            <span>{state ? `${state.stopLatencyMs} ms` : "0 ms"}</span>
          </div>
          <div className="stat">
            <span>safe-stop output</span>
            <span>{state ? (state.safeStopAsserted ? "asserted" : "not asserted") : "—"}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>machine</span>
        <span>
          {!state
            ? "—"
            : !state.machineMoving
              ? "stopped"
              : state.torqueRemovedMs != null
                ? "moving, torque off"
                : "moving"}
        </span>
      </div>
      {state?.standstillMs != null && (
        <div className="stat">
          <span>at rest (estimate)</span>
          <span>{state.standstillMs} ms</span>
        </div>
      )}
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedMs} ms` : "t+0 ms"}</span>
      </div>
      <Ledger
        title="Frame ledger (illustrative)"
        lines={frameLedger}
        phase={state?.phase ?? null}
        total="glass to glass"
      />
      <Ledger
        title="Stop ledger (illustrative)"
        lines={stopLedger}
        phase={state?.phase ?? null}
        total={silentScenario ? "silent to torque off" : "hang to torque off"}
      />
      <div className="mini" style={{ marginTop: 8 }}>
        Both ledgers close exactly: the totals are the sums of their lines and
        nothing else. The count of safety actions depending on the AI stack is
        worked out from the map&apos;s dependency graph and reads zero
        throughout; with the stop routed through the application the same
        calculation gives two.
        {silentScenario
          ? " In this scenario the stop has no decision stage: the run permit lapses by itself."
          : ""}{" "}
        NVIDIA documents the parts. The stop chain
        shown, the heartbeat window and every millisecond are this
        twin&apos;s illustration, not NVIDIA measurements.
      </div>
    </div>
  );
}

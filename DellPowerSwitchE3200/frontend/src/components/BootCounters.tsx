import type { BootPhase, BootState } from "../types";

const PHASE_LABEL: Record<BootPhase, string> = {
  off: "off — AC only",
  standby: "standby power",
  poweron: "power-on · CPU · fans",
  onie: "ONIE bootloader",
  nos: "network OS booting",
  dataplane: "programming the ASIC",
  ports: "ports & PoE",
  forwarding: "forwarding traffic",
};

export function BootCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BootState | null;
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
        <span>
          {stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>total draw (incl. PoE)</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      {state?.pdTotalW != null && state.cableTotalW != null && (
        <>
          <div className="stat">
            <span>PoE at the devices</span>
            <span>{Math.round(state.pdTotalW)} W</span>
          </div>
          <div className="stat">
            <span>PoE lost in cable</span>
            <span>{Math.round(state.cableTotalW)} W</span>
          </div>
          <div className="stat">
            <span>bundle core (estimate)</span>
            <span>{state.bundleCoreC?.toFixed(1)} C</span>
          </div>
        </>
      )}
      {state?.devicesUp != null && (
        <>
          <div className="stat">
            <span>devices powered</span>
            <span>{state.devicesPowered}</span>
          </div>
          <div className="stat">
            <span>devices working</span>
            <span>{state.devicesUp}</span>
          </div>
          <div className="stat">
            <span>longest dark so far</span>
            <span>{state.deviceDarkSeconds} s</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>fan speed</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>forwarding</span>
        <span>{state ? `${state.dataRateGbps} Gbps` : "0 Gbps"}</span>
      </div>
      <div className="stat">
        <span>{state?.devicesUp != null ? "since the reload" : "elapsed (typical)"}</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Watts and timings are typical values meant to show shape and order of
        magnitude, not a measurement of your switch. Most of the wattage is the
        PoE budget handed to attached devices, so total draw jumps when PoE
        powers up.
      </div>
    </div>
  );
}

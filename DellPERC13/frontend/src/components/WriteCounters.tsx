import type {
  CachePolicy,
  ControllerSource,
  EnergyBudget,
  PolicyOutcome,
  WritePhase,
  WriteState,
} from "../types";

const PHASE_LABEL: Record<WritePhase, string> = {
  charge: "pack charging",
  armed: "pack armed",
  write: "writes arriving",
  ack: "acknowledged",
  parity: "parity and flush",
  cut: "power cut",
  save: "saving cache to flash",
  dark: "dark",
  restore: "restoring",
  flush: "flushing preserved writes",
  consistent: "consistent",
  deadcard: "controller does not start",
  replace: "new card fitted",
  import: "drives imported",
  check: "consistency check",
};

const POLICY_LABEL: Record<CachePolicy, string> = {
  "write-through": "write-through (drives first)",
  "write-back": "write-back (cache first)",
  off: "not accepting writes",
};

const SOURCE_LABEL: Record<ControllerSource, string> = {
  server: "the server's power rail",
  pack: "the energy pack alone",
  none: "nothing",
};

function n(v: number): string {
  return v.toLocaleString("en-US");
}

function j(v: number): string {
  return `${Math.round(v)} J`;
}

function us(v: number): string {
  return `${Number.isInteger(v) ? v : v.toFixed(1)} µs`;
}

function clock(ms: number): string {
  const s = ms / 1000;
  if (s < 120) return `${s.toFixed(s < 10 ? 2 : 0)} s`;
  if (s < 7200) return `${(s / 60).toFixed(1)} min`;
  if (s < 172800) return `${(s / 3600).toFixed(1)} h`;
  return `${(s / 86400).toFixed(1)} days`;
}

export function WriteCounters({
  state,
  stepIndex,
  stepCount,
  energy,
  policies,
  writeKib,
}: {
  state: WriteState | null;
  stepIndex: number;
  stepCount: number;
  energy: EnergyBudget | null;
  policies: PolicyOutcome[];
  writeKib: number;
}) {
  return (
    <>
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
          <span>acknowledged writes lost</span>
          <span className="hero">
            {state ? n(state.acknowledgedWritesLost) : 0}
          </span>
        </div>
        <div className="stat">
          <span>server power</span>
          <span>{state ? (state.serverPower ? "on" : "off") : "—"}</span>
        </div>
        <div className="stat">
          <span>controller runs on</span>
          <span>{state ? SOURCE_LABEL[state.controllerSource] : "—"}</span>
        </div>
        <div className="stat">
          <span>cache policy</span>
          <span>{state ? POLICY_LABEL[state.cachePolicy] : "—"}</span>
        </div>
        <div className="stat">
          <span>energy pack</span>
          <span>
            {state
              ? `${j(state.packJoules)} · ${Math.round(state.packPercent)}%${
                  state.packArmed ? " · armed" : " · below threshold"
                }`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>acknowledged to the host</span>
          <span className="hero">{state ? n(state.writesAcknowledged) : 0}</span>
        </div>
        <div className="stat">
          <span>on the drives</span>
          <span>{state ? n(state.writesOnDrives) : 0}</span>
        </div>
        <div className="stat">
          <span>in cache memory only</span>
          <span>{state ? n(state.writesInCache) : 0}</span>
        </div>
        <div className="stat">
          <span>preserved in flash</span>
          <span>{state ? n(state.writesInFlash) : 0}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Ledger: {n(state.writesOnDrives)} drives + {n(state.writesInCache)}{" "}
            cache + {n(state.writesInFlash)} flash + {n(state.acknowledgedWritesLost)}{" "}
            lost = {n(state.writesAcknowledged)} acknowledged
          </div>
        )}
        <div className="stat">
          <span>arrived, not yet acknowledged</span>
          <span>{state ? n(state.writesPending) : 0}</span>
        </div>
        <div className="stat">
          <span>unacknowledged writes dropped</span>
          <span>{state ? n(state.unackedWritesDropped) : 0}</span>
        </div>
        <div className="stat">
          <span>held only by the controller</span>
          <span>{state ? `${n(Math.round(state.exposedMb))} MiB` : "—"}</span>
        </div>
        <div className="stat">
          <span>cache-to-flash save</span>
          <span>{state ? `${Math.round(state.savePercent)}%` : "—"}</span>
        </div>
        <div className="stat">
          <span>time to acknowledge</span>
          <span>
            {state && state.ackLatencyUs !== null ? us(state.ackLatencyUs) : "—"}
          </span>
        </div>
        <div className="stat">
          <span>clock</span>
          <span>{state ? clock(state.elapsedMs) : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          One write here is {writeKib} KiB. Acknowledged writes lost is
          computed on every step as acknowledged minus what is on the drives,
          in cache memory and in flash; it exists to be zero. A write that
          was never acknowledged may be dropped at the cut without breaking
          any promise: the host was not told it was done. Counts, joules,
          microseconds and the clock are illustrative.
        </div>
      </div>
      {energy && (
        <div className="an-panel">
          <h2>Is the pack big enough?</h2>
          <div className="stat">
            <span>cache to save</span>
            <span>{energy.cacheGb} GB</span>
          </div>
          <div className="stat">
            <span>flash write rate</span>
            <span>{energy.flashWriteMbPerS} MB/s</span>
          </div>
          <div className="stat">
            <span>save takes</span>
            <span>{energy.saveSeconds.toFixed(1)} s</span>
          </div>
          <div className="stat">
            <span>controller draws while saving</span>
            <span>{energy.saveWatts} W</span>
          </div>
          <div className="stat">
            <span>energy a full save needs</span>
            <span className="hero">{j(energy.saveJoules)}</span>
          </div>
          <div className="stat">
            <span>pack holds, new</span>
            <span>
              {j(energy.packNewJoules)} · {energy.marginNew.toFixed(1)}×
            </span>
          </div>
          <div className="stat">
            <span>pack holds, aged</span>
            <span>
              {j(energy.packAgedJoules)} · {energy.marginAged.toFixed(1)}×
            </span>
          </div>
          <div className="stat">
            <span>write-back allowed above</span>
            <span>{j(energy.armThresholdJoules)}</span>
          </div>
          <div className="mini" style={{ marginTop: 8 }}>
            {energy.basis}
          </div>
        </div>
      )}
      {policies.length > 0 && (
        <div className="an-panel">
          <h2>Same power cut, three policies</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Policy</th>
                <th>Time to acknowledge</th>
                <th>Acknowledged writes lost</th>
              </tr>
            </thead>
            <tbody>
              {policies.map((p) => (
                <tr key={p.case} title={p.basis}>
                  <td>
                    {p.label}
                    <span className="contract-terms">{p.basis}</span>
                  </td>
                  <td>{us(p.ackLatencyUs)}</td>
                  <td>
                    {p.acknowledgedWritesLost > 0
                      ? n(p.acknowledgedWritesLost)
                      : "none"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            The same writes and the same cut, run through the same engine.
            Write-through loses nothing and pays on every write. Write-back
            with a charged pack loses nothing and is fast. Write-back with no
            stored energy is fast and loses whatever was still in cache
            memory. Latencies are illustrative.
          </div>
        </div>
      )}
    </>
  );
}

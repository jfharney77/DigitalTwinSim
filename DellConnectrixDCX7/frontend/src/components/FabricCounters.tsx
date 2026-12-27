import type { FabricPhase, FabricState, Zone } from "../types";
import { ZONE_COLORS } from "./FabricView";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off — racked and cabled",
  boot: "director booting",
  link: "links up",
  flogi: "fabric login",
  nameserver: "name-server registration",
  zoning: "zoning",
  plogi: "port login",
  io: "I/O under credits",
  probe: "out-of-zone attempt",
  slowdrain: "slow drain",
  quarantine: "quarantine",
  steady: "steady",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 60) return `t+${s}s`;
  return `t+${Math.floor(s / 60)}m ${s % 60}s`;
}

export function FabricCounters({
  state,
  zones,
  labels,
  stepIndex,
  stepCount,
}: {
  state: FabricState | null;
  zones: Zone[];
  // Region id → label, so zones and flows read as names.
  labels: Record<string, string>;
  stepIndex: number;
  stepCount: number;
}) {
  const name = (id: string) => labels[id] ?? id;
  const flows = state ? Object.entries(state.flowGbps) : [];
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
      <div className="stat hero-stat">
        <span>frames delivered outside a zone</span>
        <span>{state ? n(state.framesOutsideZone) : "0"}</span>
      </div>
      <div className="stat">
        <span>frames discarded by zoning</span>
        <span>{state ? n(state.framesDiscardedByZoning) : "0"}</span>
      </div>
      <div className="stat">
        <span>frames sent without a credit</span>
        <span>{state ? n(state.framesSentWithoutCredit) : "0"}</span>
      </div>
      <div className="stat">
        <span>neighbour waiting for credit</span>
        <span>
          {state ? `${n(state.victimStallMicrosPerSec / 1000)} ms/s` : "0 ms/s"}
        </span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>permission</th>
            <th>done</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>fabric logins (FLOGI)</td>
            <td className="cmp-ours">{state ? `${state.devicesLoggedIn} / 5` : "—"}</td>
          </tr>
          <tr>
            <td>name-server entries</td>
            <td className="cmp-ours">{state ? `${state.namesRegistered} / 5` : "—"}</td>
          </tr>
          <tr>
            <td>zones in force</td>
            <td className="cmp-ours">{state ? `${state.zonesActive} / 3` : "—"}</td>
          </tr>
          <tr>
            <td>port logins (PLOGI)</td>
            <td className="cmp-ours">{state ? `${state.portLogins} / 3` : "—"}</td>
          </tr>
        </tbody>
      </table>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>flow (illustrative)</th>
            <th>Gb/s</th>
          </tr>
        </thead>
        <tbody>
          {flows.length === 0 && (
            <tr>
              <td>no I/O yet</td>
              <td className="cmp-ours">—</td>
            </tr>
          )}
          {flows.map(([key, gbps]) => {
            const [a, b] = key.split(">");
            return (
              <tr key={key}>
                <td>
                  {name(a)} → {name(b)}
                </td>
                <td className="cmp-ours">{gbps}</td>
              </tr>
            );
          })}
          <tr>
            <td>total</td>
            <td className="cmp-ours">{state ? state.ioGbps : 0}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {zones.length > 0 && (
        <div className="mini formula">
          Zones in the active zone set:
          {zones.map((z, i) => (
            <div key={z.name} className="zone-row">
              <i style={{ background: ZONE_COLORS[i % ZONE_COLORS.length] }} />
              <code>{z.name}</code>: {z.members.map(name).join(" + ")}
            </div>
          ))}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Two ports may exchange frames only if some zone names both. The
        first counter is computed from that rule, not typed in: every frame
        offered is either delivered inside a zone or discarded, and the
        trace offers one across a zone boundary on purpose. Coloured dots on
        the map mark zone members. Rates, the stall time and the clock are
        illustrative.
      </div>
    </div>
  );
}

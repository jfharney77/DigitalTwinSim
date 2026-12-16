import type { Arithmetic, FabricPhase, FabricState } from "../types";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off — racked and cabled",
  boot: "two fabrics booting",
  login: "devices logging in",
  zoning: "each fabric zoned",
  io: "I/O on two paths",
  grow: "port 9 cabled, unlicensed",
  pod: "Ports on Demand kit applied",
  io2: "seven hosts on two paths",
  unitfail: "switch A's unit failed",
  hostdown: "one host down",
  zonefix: "zone added on fabric B",
  failover: "every host on fabric B",
  steady: "repaired, two paths",
};

const SWITCH_NAME: Record<string, string> = { "switch-a": "A", "switch-b": "B" };

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  if (s < 172_800) return `t+${Math.round(s / 360) / 10} h`;
  return `t+${Math.round(s / 8640) / 10} days`;
}

const BUILD_LABEL: Record<string, string> = {
  "one-switch": "one switch, two cables per host",
  "two-fabric": "two switches, two fabrics",
  isl: "two switches, one fabric (ISL)",
};

export function FabricCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: FabricState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const serving = !!state && state.hostsInService > 0;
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
        <span>switches up</span>
        <span>
          {state && state.switchesUp.length > 0
            ? state.switchesUp.map((s) => SWITCH_NAME[s] ?? s).join(" + ")
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>ports cabled / licensed (per switch)</span>
        <span>{state ? `${state.portsCabled} / ${state.portsLicensed}` : "—"}</span>
      </div>
      <div className="stat">
        <span>Ports on Demand kits applied / needed</span>
        <span>{state ? `${state.podKits} / ${state.podNeeded}` : "—"}</span>
      </div>
      <div className="stat">
        <span>ports online, A / B</span>
        <span>{state ? `${state.onlinePortsA.length} / ${state.onlinePortsB.length}` : "—"}</span>
      </div>
      <div className="stat">
        <span>zones, A / B</span>
        <span>{state ? `${state.zonesA} / ${state.zonesB}` : "—"}</span>
      </div>
      {state?.zonesConfiguredA !== undefined && (
        <div className="stat">
          <span>zones configured, A / B</span>
          <span>{`${state.zonesConfiguredA} / ${state.zonesConfiguredB}`}</span>
        </div>
      )}
      <table className="cmp-table">
        <thead>
          <tr>
            <th>hosts</th>
            <th>two fabrics</th>
            <th>one switch</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>without a path</td>
            <td className="cmp-ours">{serving ? state!.hostsWithoutAPath : "—"}</td>
            <td>{serving ? state!.hostsWithoutAPathOneSwitch : "—"}</td>
          </tr>
          <tr>
            <td>in service</td>
            <td className="cmp-ours">{state ? state.hostsInService : "—"}</td>
            <td>{state ? state.hostsInService : "—"}</td>
          </tr>
          <tr>
            <td>fewest paths per LUN</td>
            <td className="cmp-ours">{serving ? `${state!.minPathsPerLun} of 2` : "—"}</td>
            <td>{serving ? (state!.hostsWithoutAPathOneSwitch ? "0 of 2" : "2 of 2") : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>hosts waiting for a licence</span>
        <span>{state ? state.hostsWaiting : 0}</span>
      </div>
      <div className="stat">
        <span>fabric logins</span>
        <span>{state ? state.logins : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {/* The build table assumes both fabrics are configured. */}
      {arithmetic && state?.pathChecks === undefined && (
        <table className="cmp-table builds-table">
          <thead>
            <tr>
              <th>build</th>
              <th>switch fails</th>
              <th>fabric event</th>
            </tr>
          </thead>
          <tbody>
            {arithmetic.builds.map((b) => (
              <tr key={b.build}>
                <td>{BUILD_LABEL[b.build] ?? b.build}</td>
                <td>{b.hostsWithoutAPathOnSwitchFailure} of {arithmetic.hosts} pathless</td>
                <td>{b.hostsWithoutAPathOnFabricEvent} of {arithmetic.hosts} pathless</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {arithmetic && (
        <div className="mini formula">
          Ports licensed = {arithmetic.basePorts} + {arithmetic.kitPorts} × kits, to{" "}
          {arithmetic.maxPorts}. Kits needed = ceil(max(0, devices − {arithmetic.basePorts}) /{" "}
          {arithmetic.kitPorts}), at most 2. A port is online when it is cabled,
          licensed and its switch's power-and-fan unit is up; a host's paths
          are the switches where its port and its array's port are both
          online and zoned together.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from the ports online, not typed in. The "one
        switch" column is the same hosts with both cables in one DS-7710B,
        the one whose unit fails. Port counts, kits, speeds and the single
        power-and-fan unit are from Dell's product page; the hosts, arrays,
        zoning and timings are illustrative. Real multipathing adds failover
        timers the twin does not model.
      </div>
    </div>
  );
}

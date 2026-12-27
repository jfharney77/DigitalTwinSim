import type { BaselineInfo, BaselineState, ComponentState } from "../types";

// The fleet as a table: one row per server, one column per firmware
// component. Each cell shows what the console last read. When the server has
// since changed, or an update is waiting, the cell says so. The counters in
// the telemetry panel are all derived from this table by the backend engine.

function Cell({
  c,
  target,
  haveBaseline,
}: {
  c: ComponentState;
  target: string;
  haveBaseline: boolean;
}) {
  const seen = c.inventoried;
  const drift = haveBaseline && seen !== null && seen !== target;
  const stale = seen !== null && seen !== c.installed;
  return (
    <td className={drift ? "fleet-drift" : seen !== null && haveBaseline ? "fleet-ok" : ""}>
      <div>{seen ?? "not read"}</div>
      {c.staged && <div className="fleet-note">queued: {c.staged}</div>}
      {stale && <div className="fleet-note">on server: {c.installed}</div>}
    </td>
  );
}

export function FleetTable({
  state,
  baseline,
}: {
  state: BaselineState;
  baseline: BaselineInfo;
}) {
  const have = state.baselineDefined;
  return (
    <div className="fleet-wrap">
      <table className="fleet-table">
        <caption>
          The fleet at this step. Cells show the console's last inventory;
          notes show what is queued and what the server now runs.
        </caption>
        <thead>
          <tr>
            <th scope="col">server</th>
            <th scope="col">group</th>
            {baseline.components.map((c) => (
              <th scope="col" key={c.id}>
                {c.label}
              </th>
            ))}
            <th scope="col">host</th>
          </tr>
          <tr className="fleet-target">
            <th scope="row" colSpan={2}>
              {have ? "baseline" : "baseline (not declared yet)"}
            </th>
            {baseline.components.map((c) => (
              <td key={c.id}>{have ? c.baselineVersion : "—"}</td>
            ))}
            <td />
          </tr>
        </thead>
        <tbody>
          {state.devices.map((d) => (
            <tr key={d.id}>
              <th scope="row">{d.name}</th>
              <td>{d.group}</td>
              {baseline.components.map((info) => {
                const c = d.components.find((x) => x.component === info.id)!;
                return (
                  <Cell
                    key={info.id}
                    c={c}
                    target={info.baselineVersion}
                    haveBaseline={have}
                  />
                );
              })}
              <td className={d.power === "rebooting" ? "fleet-down" : ""}>
                {d.power === "rebooting"
                  ? "rebooting"
                  : d.bmcRestarting
                    ? "serving (iDRAC restarting)"
                    : "serving"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

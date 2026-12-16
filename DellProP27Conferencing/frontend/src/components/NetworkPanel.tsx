import type { NetworkRow, ScenarioInfo } from "../types";

// Which way the laptop reaches the network (#scenario=<id>), with what each
// setting loses at the switch. Both rows come from that setting's own run.
const NETWORK_AFTER: Record<string, string> = {
  "monitor-ethernet": "monitor's Ethernet port",
  wifi: "Wi-Fi",
  none: "none",
};

export function NetworkPanel({
  scenarios,
  current,
  rows,
  fix,
  onPick,
}: {
  scenarios: ScenarioInfo[];
  current: string | null;
  rows: NetworkRow[];
  fix: string;
  onPick: (id: string | null) => void;
}) {
  if (scenarios.length === 0) return null;
  return (
    <section className="an-panel network-panel">
      <h2>The laptop's network</h2>
      <div className="btnrow">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          Laptop also has Wi-Fi
        </button>
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={current === s.id ? "primary" : ""}
            aria-pressed={current === s.id}
            onClick={() => onPick(s.id)}
          >
            {s.title}
          </button>
        ))}
      </div>
      {current === null && (
        <p className="mini">This trace assumes the laptop also has Wi-Fi.</p>
      )}
      {rows.length > 0 && (
        <table className="contract-table">
          <thead>
            <tr>
              <th>At the switch</th>
              <th>Devices lost</th>
              <th>Call</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.laptopNetwork}>
                <td>
                  {r.label}
                  <span className="contract-terms">{r.whatHappens}</span>
                </td>
                <td>{r.devicesLost} of 3</td>
                <td>
                  {r.callLost ? "lost" : "stays up"}
                  <span className="contract-terms">
                    network: {NETWORK_AFTER[r.networkPathAfterSwitch]}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="mini">{fix}</p>
    </section>
  );
}

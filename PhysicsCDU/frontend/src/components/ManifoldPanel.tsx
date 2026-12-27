import type { Manifold, SimEvent, SimState } from "../types";
import { DEFAULT_MANIFOLD } from "../types";

// The rack manifold as a network (DCI-068). Off, the rack's coolant is one
// stream and every bank gets the same flow. On, the engine solves supply
// header, branches and return header every tick, and each bank's silicon
// follows its own flow.

export function ManifoldPanel({
  manifold,
  state,
  level,
  onChange,
  onEvent,
}: {
  manifold: Manifold | null;
  state: SimState | null;
  level: number;
  onChange: (m: Manifold | null) => void;
  onEvent: (e: SimEvent) => void;
}) {
  const m = manifold;
  const set = (patch: Partial<Manifold>) => onChange({ ...(m ?? DEFAULT_MANIFOLD), ...patch });
  const flows = state?.bankFlowLpm;
  return (
    <div className="an-panel manifold-panel">
      <h2>Rack manifold</h2>
      <label className="field ups-check">
        <input
          type="checkbox"
          checked={m !== null}
          onChange={(e) => onChange(e.target.checked ? DEFAULT_MANIFOLD : null)}
        />
        Solve the manifold as a network
      </label>
      <span className="mini">
        {level <= 2
          ? "Off: every tray bank gets the same share of coolant. On: the pipes are drawn as they are, and the bank with the longest or most blocked path gets less."
          : "Off: one stream, an equal split. On: supply header, branches and return header solved every tick; the hottest bank is an output."}
      </span>
      {m && (
        <>
          <label className="field cfg-row">
            <span className="cfg-label">Layout</span>
            <select
              value={m.layout}
              onChange={(e) => set({ layout: e.target.value as Manifold["layout"] })}
            >
              <option value="reverse">Reverse return (in at the bottom, out at the top)</option>
              <option value="direct">Direct return (in and out at the bottom)</option>
            </select>
          </label>
          <label className="field">
            Header inner diameter {m.headerDMm} mm
            <input
              type="range" min={20} max={80} step={1} value={m.headerDMm}
              onChange={(e) => set({ headerDMm: +e.target.value })}
            />
          </label>
          <label className="field">
            Branch pressure drop {m.branchDpKpa} kPa at 60 L/min
            <input
              type="range" min={5} max={120} step={5} value={m.branchDpKpa}
              onChange={(e) => set({ branchDpKpa: +e.target.value })}
            />
          </label>
          <label className="field cfg-row">
            <span className="cfg-label">Pumps</span>
            <select
              value={m.closure}
              onChange={(e) => set({ closure: e.target.value as Manifold["closure"] })}
            >
              <option value="flow">Flow law (k^0.65), as before</option>
              <option value="curve">Pump curves meeting the network</option>
            </select>
          </label>
          <label className="field ups-check">
            <input
              type="checkbox" checked={m.balance}
              onChange={(e) => set({ balance: e.target.checked })}
            />
            Balancing orifices (set at commissioning)
          </label>
          <div className="btnrow manifold-events">
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <button
                key={i}
                title={`Half-mate bank ${i + 1}'s quick-disconnect: its branch resistance ×9`}
                onClick={() =>
                  onEvent({ atS: state?.t ?? 0, action: "set-branch-fouling", index: i, value: 9 })
                }
              >
                Half-mate QD {i + 1}
              </button>
            ))}
          </div>
          {flows && state && (
            <table className="mini manifold-table">
              <thead>
                <tr><th>Bank</th><th>Flow L/min</th><th>Out °C</th><th>Silicon °C</th></tr>
              </thead>
              <tbody>
                {flows.map((f, i) =>
                  state.bankStatus[i] === "absent" ? null : (
                    <tr key={i} className={state.hottestBank === i ? "hottest" : ""}>
                      <td>{i + 1}{state.bankStatus[i] === "tripped" ? " ✕" : ""}</td>
                      <td>{f.toFixed(1)}</td>
                      <td>{state.bankOutletC?.[i].toFixed(1)}</td>
                      <td>{state.bankChipC?.[i].toFixed(1)}</td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          )}
          {state?.manifoldEpsilon !== undefined && (
            <div className="mini manifold-readout">
              ε = {state.manifoldEpsilon.toFixed(3)} (header loss over branch loss) ·
              spread {state.flowSpreadPct?.toFixed(1)}% · {state.manifoldDpKpa?.toFixed(1)} kPa
              across the manifold · {state.manifoldHydraulicW?.toFixed(0)} W of pumping
            </div>
          )}
          <span className="mini">
            Every pressure drop, the header size and the tee loss are estimates
            (OCP and Stäubli figures bracket them; see /api/manifold). The
            lesson rests on the ratio ε, not on the kilopascals. The fitted
            k^0.65 pump law matches pump curves at two pumps and promises
            about 11% too much from a third. Friction only: momentum recovery
            in the tees is not modelled.
          </span>
        </>
      )}
    </div>
  );
}

import type { RunSummary, Scenario } from "../types";

// The lab's inputs: a profile for each of the map's four lanes, and what the
// tenant in that lane asks for. Each change is a new scenario; the page runs
// it through the backend's allocation rules and redraws the map. The
// profile names and the bounds mirror the backend's Scenario model, which
// is what enforces them, and the placement rules live in the engine.

const PROFILES = ["", "1g.10gb", "1g.20gb", "2g.20gb", "3g.40gb", "4g.40gb", "7g.80gb"];

const n = (x: number) => x.toLocaleString("en-US");

function clamp(raw: string, max: number): number | null {
  const v = Math.round(Number(raw));
  return Number.isFinite(v) ? Math.min(max, Math.max(0, v)) : null;
}

export function LabControls({
  scenario,
  summary,
  onChange,
}: {
  scenario: Scenario;
  summary: RunSummary | null;
  onChange: (next: Scenario) => void;
}) {
  const set = (key: keyof Scenario, i: number, value: string | number) => {
    const next = [...scenario[key]] as (string | number)[];
    next[i] = value;
    onChange({ ...scenario, [key]: next });
  };
  return (
    <>
      <div className="lab-controls lab-lanes">
        {[0, 1, 2, 3].map((i) => (
          <div className="lab-lane" key={i} role="group" aria-label={`Lane ${i + 1}`}>
            <label className="field">
              Lane {i + 1} profile
              <select
                className={`lab-input-profile-${i + 1}`}
                value={scenario.profiles[i]}
                onChange={(e) => set("profiles", i, e.target.value)}
              >
                {PROFILES.map((p) => (
                  <option key={p} value={p}>
                    {p || "no instance"}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              Demand, units
              <input
                type="number"
                className={`lab-input-demand-${i + 1}`}
                min={0}
                max={1400}
                step={10}
                value={scenario.demandUnits[i]}
                onChange={(e) => {
                  const v = clamp(e.target.value, 1400);
                  if (v !== null) set("demandUnits", i, v);
                }}
              />
            </label>
            <label className="field">
              Memory need, GB
              <input
                type="number"
                className={`lab-input-memory-${i + 1}`}
                min={0}
                max={80}
                step={1}
                value={scenario.memoryGb[i]}
                onChange={(e) => {
                  const v = clamp(e.target.value, 80);
                  if (v !== null) set("memoryGb", i, v);
                }}
              />
            </label>
          </div>
        ))}
      </div>
      <p className="lab-run-stats">
        Lanes are created top to bottom, each at the first memory position its
        profile may start at. One unit is a hundredth of an SM slice.
      </p>
      {summary && (
        <p className="lab-run-stats">
          This run: <strong>{n(summary.instancesCreated)}</strong> instances created,{" "}
          <strong>{n(summary.placementErrors)}</strong> refused,{" "}
          <strong>{n(summary.smSlicesAllocated)}</strong> SM slices and{" "}
          <strong>{n(summary.memorySlicesAllocated)}</strong> memory slices allocated.{" "}
          <strong>{n(summary.deliveredUnits)}</strong> of {n(summary.demandUnits)} units
          delivered, <strong>{n(summary.tenantsOutOfMemory)}</strong> tenants out of memory,{" "}
          <strong>{n(summary.idleUnits)}</strong> units idle,{" "}
          <strong>{summary.strandedPercent}%</strong> of the GPU stranded. Taking turns
          would deliver <strong>{n(summary.cfDeliveredUnits)}</strong>, and a fault would
          disturb <strong>{n(summary.cfNeighboursDisturbed)}</strong> neighbours there
          against <strong>{n(summary.neighboursDisturbed)}</strong> here.
        </p>
      )}
    </>
  );
}

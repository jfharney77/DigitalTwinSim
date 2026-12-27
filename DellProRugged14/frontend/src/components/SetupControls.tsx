import type { Setup } from "../build";

/** Machine, second bay and weather for the shift page. */
export function SetupControls({ setup, onChange }: { setup: Setup; onChange: (s: Setup) => void }) {
  return (
    <div className="an-panel setup-panel">
      <h2>Build and conditions</h2>
      <label className="field">
        Machine
        <select value={setup.model} onChange={(e) => onChange({ ...setup, model: e.target.value as Setup["model"] })}>
          <option value="rb14250">Pro Rugged 14</option>
          <option value="ra13250">Pro Rugged 13</option>
          <option value="pr713260">Pro Rugged 13 Extreme</option>
        </select>
      </label>
      <label className="field">
        Weather
        <select
          value={setup.cold ? "cold" : "mild"}
          onChange={(e) => onChange({ ...setup, cold: e.target.value === "cold", secondBay: "pack" })}
        >
          <option value="mild">Mild day</option>
          <option value="cold">Cold shift, -29 °C</option>
        </select>
      </label>
      {setup.cold ? (
        <label className="field">
          Spare packs kept
          <select value={setup.spare} onChange={(e) => onChange({ ...setup, spare: e.target.value as Setup["spare"] })}>
            <option value="pocket">In an inner pocket</option>
            <option value="vehicle20">In the vehicle, 20 min</option>
            <option value="vehicle90">In the vehicle, 90 min</option>
          </select>
        </label>
      ) : (
        <label className="field">
          Second bay
          <select
            value={setup.secondBay}
            onChange={(e) => onChange({ ...setup, secondBay: e.target.value as Setup["secondBay"] })}
          >
            <option value="pack">Battery pack</option>
            <option value="airbay">Blank airbay cover</option>
          </select>
        </label>
      )}
    </div>
  );
}

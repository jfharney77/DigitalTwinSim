import type { AntiFlicker, Mode, Scenario } from "../types";
import { MODES } from "../types";

// The lab's inputs: the starting mode, up to three switches, the lamp, HDR
// and the call's length. The panel only edits the Scenario; grading is the
// backend's.
export function LabControls({
  scenario,
  onChange,
}: {
  scenario: Scenario;
  onChange: (s: Scenario) => void;
}) {
  const set = (patch: Partial<Scenario>) => onChange({ ...scenario, ...patch });
  const switches = [0, 1, 2].map((i) => scenario.switches[i] ?? null);
  const setSwitch = (i: number, minute: number | null, mode: Mode) => {
    const next = switches.map((s, j) => (j === i ? (minute === null ? null : { minute, mode }) : s));
    set({ switches: next.filter((s): s is { minute: number; mode: Mode } => s !== null) });
  };
  return (
    <div className="lab-controls">
      <label className="field">
        Starting mode
        <select value={scenario.mode} onChange={(e) => set({ mode: e.target.value as Mode })}>
          {MODES.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </label>
      {switches.map((sw, i) => (
        <label className="field" key={i}>
          Switch {i + 1}
          <span>
            <input
              type="number"
              min={1}
              max={60}
              placeholder="minute"
              value={sw?.minute ?? ""}
              onChange={(e) =>
                setSwitch(i, e.target.value === "" ? null : Number(e.target.value), sw?.mode ?? "1080p30")
              }
            />{" "}
            <select
              value={sw?.mode ?? "1080p30"}
              onChange={(e) => setSwitch(i, sw?.minute ?? 30, e.target.value as Mode)}
            >
              {MODES.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </span>
        </label>
      ))}
      <label className="field">
        Lamp on at minute (blank for off)
        <input
          type="number"
          min={0}
          max={60}
          value={scenario.lampOnMinute ?? ""}
          onChange={(e) => set({ lampOnMinute: e.target.value === "" ? null : Number(e.target.value) })}
        />
      </label>
      <label className="field">
        DOL-HDR on at minute (blank for off)
        <input
          type="number"
          min={0}
          max={60}
          value={scenario.hdrOnMinute ?? ""}
          onChange={(e) => set({ hdrOnMinute: e.target.value === "" ? null : Number(e.target.value) })}
        />
      </label>
      <label className="field">
        Anti-flicker, whole call
        <select
          className="lab-anti-flicker"
          value={scenario.antiFlicker ?? "off"}
          onChange={(e) => set({ antiFlicker: e.target.value as AntiFlicker })}
        >
          <option value="off">off</option>
          <option value="50">50 Hz</option>
          <option value="60">60 Hz</option>
        </select>
      </label>
      <label className="field">
        Call length, minutes
        <input
          type="number"
          min={0}
          max={60}
          value={scenario.callMinutes}
          onChange={(e) => set({ callMinutes: Number(e.target.value) })}
        />
      </label>
    </div>
  );
}

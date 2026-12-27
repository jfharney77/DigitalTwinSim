import { PROCESSORS, type Config } from "../config";
import type { Basis, DayState } from "../types";

const BASIS_TEXT: Record<Basis, string> = {
  "dell-claim": "Dell tested this machine and processor for this work",
  borrowed: "borrowed from a claim on another processor",
  estimate: "the twin's estimate",
};

function Picker<T extends string | number>({
  label,
  value,
  options,
  onPick,
}: {
  label: string;
  value: T;
  options: { id: T; name: string }[];
  onPick: (v: T) => void;
}) {
  return (
    <div className="picker" role="group" aria-label={label}>
      {options.map((o) => (
        <button
          key={o.id}
          className={o.id === value ? "active" : ""}
          aria-pressed={o.id === value}
          onClick={() => onPick(o.id)}
        >
          {o.name}
        </button>
      ))}
    </div>
  );
}

export function ConfigPanel({
  config,
  onConfig,
}: {
  config: Config;
  onConfig: (c: Config) => void;
}) {
  return (
    <div className="an-panel">
      <h2>Configuration</h2>
      <Picker
        label="Laptop"
        value={config.machine}
        options={[
          { id: "ds14260", name: "Dell 14S" },
          { id: "ds16260", name: "Dell 16S" },
        ]}
        onPick={(machine) => {
          const kept = PROCESSORS[machine].some((p) => p.id === config.processor);
          onConfig({ ...config, machine, processor: kept ? config.processor : "355" });
        }}
      />
      <Picker
        label="Processor"
        value={config.processor}
        options={PROCESSORS[config.machine]}
        onPick={(processor) => onConfig({ ...config, processor })}
      />
      <Picker
        label="Panel"
        value={config.panel}
        options={[
          { id: "lcd", name: "LCD" },
          { id: "oled", name: "OLED" },
        ]}
        onPick={(panel) => onConfig({ ...config, panel })}
      />
      <Picker
        label="Brightness"
        value={config.nits}
        options={[
          { id: 150, name: "150 nits" },
          { id: 300, name: "300 nits" },
        ]}
        onPick={(nits) => onConfig({ ...config, nits })}
      />
      <div className="mini">Dell ran all six battery tests at 150 nits.</div>
    </div>
  );
}

export function DayCounters({
  state,
  stepIndex,
  stepCount,
  batteryWh,
}: {
  state: DayState | null;
  stepIndex: number;
  stepCount: number;
  batteryWh: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>Dell's claim as watts</span>
        <span className="hero">
          {state?.claimWatts != null ? `${state.claimWatts.toFixed(2)} W` : "none"}
        </span>
      </div>
      {state?.claimHours != null && (
        <div className="mini runtime-sum claim-line">
          {batteryWh} Wh ÷ {state.claimHours} h, tested on a {state.claimProcessor}.
        </div>
      )}
      <div className="stat">
        <span>modelled draw</span>
        <span className="hero">{state ? `${state.systemWatts.toFixed(2)} W` : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          Panel {state.panelWatts.toFixed(2)} W (estimate) + platform{" "}
          {state.platformWatts.toFixed(2)} W. Basis: {BASIS_TEXT[state.basis]}.
        </div>
      )}
      <div className="stat">
        <span>drawn so far</span>
        <span>{state ? `${state.drawnWh.toFixed(2)} Wh` : "—"}</span>
      </div>
      <div className="stat">
        <span>battery left</span>
        <span>
          {state ? `${state.batteryWhRemaining.toFixed(2)} / ${batteryWh} Wh` : `${batteryWh} Wh`}
        </span>
      </div>
      <div className="stat">
        <span>hours left at this draw</span>
        <span>{state ? `${state.hoursLeft.toFixed(1)} h` : "—"}</span>
      </div>
    </div>
  );
}

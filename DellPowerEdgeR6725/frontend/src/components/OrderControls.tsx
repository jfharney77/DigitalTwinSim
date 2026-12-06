import type { Options, OrderRequest } from "../types";

// The order picker and the playback buttons. Every choice comes from
// GET /api/options, so the page hard-codes no processor, chassis or class.
export function OrderControls({
  options,
  order,
  onOrder,
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
}: {
  options: Options | null;
  order: OrderRequest;
  onOrder: (o: OrderRequest) => void;
  speed: number;
  running: boolean;
  done: boolean;
  phaseLabel: string;
  onSpeed: (s: number) => void;
  onRun: () => void;
  onPause: () => void;
  onStep: () => void;
  onReset: () => void;
}) {
  return (
    <>
      <div className="an-panel order-panel">
        <h2>The order</h2>
        <label className="field">
          Processors (two)
          <select
            aria-label="Processor"
            value={order.cpu}
            onChange={(e) => onOrder({ ...order, cpu: e.target.value })}
          >
            {options?.cpus.map((c) => (
              <option key={c.model} value={c.model}>
                EPYC {c.model} · {c.cores} cores · {c.tdpWatts} W
                {c.inMatrix ? "" : " · no matrix row"}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Drive chassis
          <select
            aria-label="Drive chassis"
            value={order.chassis}
            onChange={(e) => onOrder({ ...order, chassis: e.target.value })}
          >
            {options?.chassis.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Room (ASHRAE class)
          <select
            aria-label="ASHRAE class"
            value={order.ashrae}
            onChange={(e) => onOrder({ ...order, ashrae: e.target.value })}
          >
            {options?.classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.id} · inlet {c.minC} to {c.maxC} °C
              </option>
            ))}
          </select>
        </label>
        {options && (
          <div className="mini">
            Dell&apos;s UK configurator labels its heat sink for processors of{" "}
            {options.storeHeatsinkLineWatts} W or less. The verdict for every
            pick comes from the thermal tables in Dell&apos;s manual.
          </div>
        )}
      </div>
      <div className="an-panel">
        <h2>Playback</h2>
        <div className="btnrow tw-controls-bar">
          {running ? (
            <button className="primary" onClick={onPause}>
              Pause
            </button>
          ) : (
            <button className="primary" onClick={onRun}>
              Run
            </button>
          )}
          <button onClick={onStep}>Step</button>
          <button onClick={onReset}>Reset</button>
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          Speed
          <input
            type="range"
            min={1}
            max={20}
            value={speed}
            onChange={(e) => onSpeed(Number(e.target.value))}
          />
        </label>
        <div className="phase">
          {done ? "✓ " : ""}
          {phaseLabel}
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          The trace is a fixed sequence computed by the backend; Run only
          plays it back. Step walks one event at a time. The first three
          steps happen on the configurator, the rest in the rack. Settling to
          a steady temperature stays on screen longest.
        </div>
      </div>
    </>
  );
}

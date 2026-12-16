import { useEffect, useState } from "react";
import { fetchPool } from "../api";
import { useLevel } from "../level";
import type { PoolInputs, PoolResponse } from "../types";
import { PoolShelf } from "./PoolShelf";

const DEFAULTS: PoolInputs = {
  laptops: 3, shifts: 3, bays: 1, packs: 10, chargeH: 2, outdoorW: 17, cabW: 8.5,
};

const SLIDERS: { key: keyof PoolInputs; label: string; min: number; max: number; step: number; unit: string }[] = [
  { key: "laptops", label: "Laptops", min: 1, max: 12, step: 1, unit: "" },
  { key: "shifts", label: "Shifts a day", min: 1, max: 3, step: 1, unit: "" },
  { key: "bays", label: "Charger bays", min: 1, max: 8, step: 1, unit: "" },
  { key: "packs", label: "Packs owned", min: 2, max: 60, step: 1, unit: "" },
  { key: "chargeH", label: "Hours to charge an empty pack", min: 1, max: 6, step: 0.5, unit: " h" },
  { key: "outdoorW", label: "Draw outdoors", min: 4, max: 40, step: 0.5, unit: " W" },
  { key: "cabW", label: "Draw in the vehicle", min: 4, max: 40, step: 0.5, unit: " W" },
];

/** "day 2, 13:00", counted from the start of the first shift. */
function when(seconds: number): string {
  const minutes = Math.round(seconds / 60);
  const day = Math.floor(minutes / 1440) + 1;
  const h = Math.floor((minutes % 1440) / 60);
  const m = minutes % 60;
  return `day ${day}, ${h} h ${String(m).padStart(2, "0")} min`;
}

export function PoolPage() {
  const level = useLevel();
  const [inputs, setInputs] = useState<PoolInputs>(DEFAULTS);
  const [data, setData] = useState<PoolResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hour, setHour] = useState(0);

  useEffect(() => {
    let stale = false;
    const isDefault = (Object.keys(DEFAULTS) as (keyof PoolInputs)[]).every((k) => inputs[k] === DEFAULTS[k]);
    fetchPool(inputs, isDefault)
      .then((r) => {
        if (stale) return;
        setData(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [inputs, level]);

  const change = (key: keyof PoolInputs, value: number) =>
    setInputs((was) => {
      const next = { ...was, [key]: value };
      // Every laptop has two packs in it, so a crew owns at least that many.
      next.packs = Math.max(next.packs, 2 * next.laptops);
      return next;
    });

  const frame = data ? data.frames[Math.min(hour, data.frames.length - 1)] : null;
  const last = data ? data.frames.length - 1 : 0;

  return (
    <div className="pool-page">
      <div className="an-hero">
        <h2>{data?.introTitle ?? "Who charges the spares"}</h2>
        <p>{data?.intro}</p>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      <div className="pool-grid">
        <section className="an-panel pool-inputs">
          <h2>The crew</h2>
          {SLIDERS.map((s) => (
            <label className="field" key={s.key}>
              <span>
                {s.label}: <strong>{inputs[s.key]}{s.unit}</strong>
              </span>
              <input
                type="range"
                aria-label={s.label}
                min={s.key === "packs" ? 2 * inputs.laptops : s.min}
                max={s.max}
                step={s.step}
                value={inputs[s.key]}
                onChange={(e) => change(s.key, Number(e.target.value))}
              />
            </label>
          ))}
          <button onClick={() => setInputs(DEFAULTS)}>Reset the crew</button>
        </section>

        <div className="pool-main">
          {data && frame && (
            <>
              <section className={`an-panel pool-verdict pool-${data.outcome}`}>
                <h2>
                  {data.firstNoFullSeconds === null
                    ? data.outcome === "on_stock"
                      ? `No empty shelf in ${data.days} days, but the bays are falling behind`
                      : `No empty shelf in ${data.days} days`
                    : `First empty shelf: ${when(data.firstNoFullSeconds)}`}
                </h2>
                <p>{data.verdict}</p>
                <p>
                  {data.firstDarkSeconds === null
                    ? "No laptop goes dark this week."
                    : `First laptop goes dark: ${when(data.firstDarkSeconds)}.`}
                </p>
                <p className="mini">Times are counted from the start of the first shift.</p>
              </section>

              <section className="an-panel">
                <div className="btnrow">
                  <button onClick={() => setHour((h) => Math.max(0, h - 1))} disabled={hour <= 0}>
                    Previous hour
                  </button>
                  <button onClick={() => setHour((h) => Math.min(last, h + 1))} disabled={hour >= last}>
                    Next hour
                  </button>
                  <button
                    onClick={() => setHour(Math.ceil((data.firstNoFullSeconds ?? 0) / 3600))}
                    disabled={data.firstNoFullSeconds === null}
                  >
                    Go to the first empty shelf
                  </button>
                </div>
                <label className="field pool-scrub">
                  <span className="pool-hour">
                    Hour {frame.hour} ({when(frame.hour * 3600)}), {frame.onShift ? "on shift" : "between shifts"}
                  </span>
                  <input
                    type="range"
                    aria-label="Hour of the week"
                    min={0}
                    max={last}
                    value={Math.min(hour, last)}
                    onChange={(e) => setHour(Number(e.target.value))}
                  />
                </label>
                <PoolShelf frame={frame} laptops={data.inputs.laptops} bays={data.inputs.bays} />
              </section>

              <section className="an-panel">
                <h2>What the week needs</h2>
                <table className="pool-table">
                  <tbody>
                    <tr><th>One shift</th><td>{data.shiftWh} Wh over {data.shiftHours} h</td></tr>
                    <tr><th>The crew uses a day</th><td>{data.dailyWh} Wh, {data.fullPacksPerDay} full packs</td></tr>
                    <tr><th>One bay delivers a day</th><td>{data.bayWhPerDay} Wh, enough for {data.laptopsPerBay} such laptops</td></tr>
                    <tr><th>Bays needed, at least</th><td>{data.bayBound} by energy alone, so {data.baysNeededAtLeast}</td></tr>
                    <tr>
                      <th>Fewest bays with {data.inputs.packs} packs</th>
                      <td>{data.minBays ?? "no number of bays; more packs are needed"}</td>
                    </tr>
                    <tr>
                      <th>Fewest packs with {data.inputs.bays} {data.inputs.bays === 1 ? "bay" : "bays"}</th>
                      <td>{data.minPacks ?? "no number holds for ever; more bays are needed"}</td>
                    </tr>
                    <tr><th>Swaps in the week</th><td>{data.swaps}</td></tr>
                    <tr><th>Charge cycles per pack a year</th><td>{data.cyclesPerPackPerYear} full-pack equivalents</td></tr>
                  </tbody>
                </table>
                <p className="mini">
                  The one-shift trace hands the pool{" "}
                  {data.tracePulls.map((p) => `pack ${p.pack} at ${p.whLeft} Wh (${p.socPercent}%)`).join(" and ")}.
                </p>
              </section>

              <section className="an-panel">
                <h2>Where the figures come from</h2>
                {data.assumptions.map((a) => (
                  <p className="an-desc" key={a}>{a}</p>
                ))}
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

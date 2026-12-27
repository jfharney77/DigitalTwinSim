import { useEffect, useMemo, useState } from "react";
import { fetchCart } from "../api";
import { evaluate, watts, type ChargeMode, type Constants, type Inputs } from "../cart";
import { useLevel } from "../level";
import type { CartResponse } from "../types";

// The two tables behind the twin, then the same arithmetic on the reader's
// own day, pack and circuit. Every constant comes from /api/cart.

const MODE_NAME: Record<ChargeMode, string> = {
  standard: "Standard",
  express: "ExpressCharge",
  boost: "Boost",
};

function Num({
  label,
  value,
  min,
  max,
  step,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="calc-num">
      <span>{label}</span>
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        step={step}
        onChange={(e) => {
          const v = Number(e.target.value);
          if (Number.isFinite(v)) onChange(Math.min(max, Math.max(min, v)));
        }}
      />
    </label>
  );
}

function Calculator({ data }: { data: CartResponse }) {
  const k: Constants = useMemo(
    () => ({
      batteryWh: data.batteryWh,
      chargeEfficiency: data.chargeEfficiency,
      adapterEfficiency: data.adapterEfficiency,
      packW: Object.fromEntries(data.modes.map((m) => [m.mode, m.packW])) as Record<
        ChargeMode,
        number
      >,
    }),
    [data],
  );
  const start: Inputs = useMemo(
    () => ({
      day: data.day.map((d) => ({ hours: d.hours, watts: d.watts })),
      healthPct: 100,
      units: data.units,
      volts: data.volts,
      breakerA: data.breakerA,
      continuousFraction: data.continuousFraction,
      mode: "express",
      bankSize: 0,
    }),
    [data],
  );
  const [inp, setInp] = useState<Inputs>(start);
  const r = evaluate(inp, k, data.boostUntil);
  const set = (patch: Partial<Inputs>) => setInp((old) => ({ ...old, ...patch }));
  const setSegment = (i: number, patch: { hours?: number; watts?: number }) =>
    setInp((old) => ({
      ...old,
      day: old.day.map((s, j) => (j === i ? { ...s, ...patch } : s)),
    }));

  const modeLine =
    inp.mode === "boost" && !r.boostRuns
      ? `Boost does not run: the packs come back at ${r.leftPct.toFixed(
          1,
        )}%, above its ${(100 * data.boostUntil).toFixed(0)}% range. The cart charges at the ExpressCharge power.`
      : `${MODE_NAME[inp.mode]} on ${r.unitsAtOnce} at once, ${r.unitWallW.toFixed(1)} W each at the wall.`;
  const verdict = r.overBreaker
    ? "Over the breaker's rating."
    : r.overLimit
      ? "Over the limit, under the breaker's rating."
      : "Inside the limit.";

  return (
    <section className="an-card calc">
      <h3>Your day, your pack, your circuit</h3>
      <p className="mini">
        Starts from the twin's estimates. Change any of them; nothing here is a Dell figure
        except the {data.batteryWh} Wh pack and the two fast-charge points.
      </p>
      <div className="calc-grid">
        <div>
          <h4>The day</h4>
          {data.day.map((d, i) => (
            <div className="calc-seg" key={d.id}>
              <span>{d.label}</span>
              <Num
                label="hours"
                value={inp.day[i].hours}
                min={0}
                max={24}
                step={0.25}
                onChange={(hours) => setSegment(i, { hours })}
              />
              <Num
                label="watts"
                value={inp.day[i].watts}
                min={0}
                max={30}
                step={0.1}
                onChange={(w) => setSegment(i, { watts: w })}
              />
            </div>
          ))}
          <Num
            label="pack health, %"
            value={inp.healthPct}
            min={40}
            max={100}
            step={1}
            onChange={(healthPct) => set({ healthPct })}
          />
          <div className="calc-out calc-day">
            <span className="calc-big">{r.leftPct.toFixed(1)}% left</span>
            <span className="mini">
              The day uses {r.dayWh.toFixed(1)} Wh of {r.usableWh.toFixed(1)} Wh.{" "}
              {r.emptyAtHours === null
                ? `${r.leftWh.toFixed(1)} Wh is left.`
                : `The pack is empty ${r.emptyAtHours.toFixed(1)} hours in.`}
            </span>
          </div>
        </div>
        <div>
          <h4>The cart</h4>
          <div className="picker" role="group" aria-label="Charge mode">
            {(["standard", "express", "boost"] as ChargeMode[]).map((m) => (
              <button
                key={m}
                className={m === inp.mode ? "active" : ""}
                aria-pressed={m === inp.mode}
                onClick={() => set({ mode: m })}
              >
                {MODE_NAME[m]}
              </button>
            ))}
          </div>
          <div className="picker" role="group" aria-label="Banks">
            {[
              { size: 0, name: "All at once" },
              { size: 15, name: "Banks of 15" },
              { size: 10, name: "Banks of 10" },
            ].map((b) => (
              <button
                key={b.size}
                className={b.size === inp.bankSize ? "active" : ""}
                aria-pressed={b.size === inp.bankSize}
                onClick={() => set({ bankSize: b.size })}
              >
                {b.name}
              </button>
            ))}
          </div>
          <Num label="laptops" value={inp.units} min={1} max={60} step={1} onChange={(units) => set({ units })} />
          <Num label="volts" value={inp.volts} min={100} max={240} step={1} onChange={(volts) => set({ volts })} />
          <Num
            label="breaker, amps"
            value={inp.breakerA}
            min={5}
            max={32}
            step={1}
            onChange={(breakerA) => set({ breakerA })}
          />
          <Num
            label="share of the breaker to use, %"
            value={Math.round(inp.continuousFraction * 100)}
            min={50}
            max={100}
            step={5}
            onChange={(pct) => set({ continuousFraction: pct / 100 })}
          />
          <div className="calc-out calc-cart">
            <span className="calc-big">
              {watts(r.cartW)} W of {watts(r.limitW)} W
            </span>
            <span className="mini">
              {modeLine} {r.cartAmps.toFixed(1)} A. {verdict} At most {r.maxUnits} laptops fit at
              once.
            </span>
          </div>
        </div>
      </div>
      <button onClick={() => setInp(start)}>Back to the twin's estimates</button>
    </section>
  );
}

export function CartPage() {
  const [data, setData] = useState<CartResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchCart()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  return (
    <div className="claims-page">
      <div className="an-hero">
        <h2>The day and the cart, as two tables</h2>
        <p>
          A pack is watt-hours and a circuit is watts. The first table spends the pack over a
          school day; the second puts 30 chargers on one wall circuit.
        </p>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <section className="an-card">
            <h3>A school day on {data.batteryWh} Wh (every watt an estimate)</h3>
            <table className="fit-table day-table">
              <thead>
                <tr>
                  <th>Stretch</th>
                  <th>Hours</th>
                  <th>Watts</th>
                  <th>Wh</th>
                </tr>
              </thead>
              <tbody>
                {data.day.map((d) => (
                  <tr key={d.id}>
                    <td>{d.label}</td>
                    <td>{d.hours.toFixed(1)}</td>
                    <td>{d.watts.toFixed(1)}</td>
                    <td>{(d.hours * d.watts).toFixed(1)}</td>
                  </tr>
                ))}
                <tr>
                  <th>Total</th>
                  <th>{data.day.reduce((s, d) => s + d.hours, 0).toFixed(1)}</th>
                  <th></th>
                  <th>{data.dayWh.toFixed(1)}</th>
                </tr>
              </tbody>
            </table>
            <table className="fit-table health-table">
              <thead>
                <tr>
                  <th>Pack health</th>
                  <th>Holds when full</th>
                  <th>Left at the end of the day</th>
                </tr>
              </thead>
              <tbody>
                {data.health.map((h) => (
                  <tr key={h.healthPct}>
                    <td>{h.healthPct}%</td>
                    <td>{h.usableWh.toFixed(1)} Wh</td>
                    <td>
                      {h.leftWh.toFixed(1)} Wh, {h.leftPct.toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section className="an-card">
            <h3>
              {data.units} laptops on {data.volts} V, {data.breakerA} A: {watts(data.limitW)} W at{" "}
              {(100 * data.continuousFraction).toFixed(0)}%, {watts(data.breakerW)} W at the
              breaker's rating
            </h3>
            <table className="fit-table mode-table">
              <thead>
                <tr>
                  <th>Charge mode</th>
                  <th>Into the pack</th>
                  <th>At the wall</th>
                  <th>{data.units} laptops</th>
                  <th>Fit under {watts(data.limitW)} W</th>
                </tr>
              </thead>
              <tbody>
                {data.modes.map((m) => (
                  <tr key={m.mode}>
                    <td>
                      {m.name}
                      <span className="mini mode-basis">
                        {m.dellPoint ? `${m.dellPoint}: ` : ""}
                        {m.basis}
                      </span>
                    </td>
                    <td>{m.packW.toFixed(2)} W</td>
                    <td>{m.wallW.toFixed(1)} W</td>
                    <td>
                      {watts(m.cartW)} W, {m.cartAmps.toFixed(1)} A
                      <span className="mini mode-basis">{m.fits ? "fits" : "over the limit"}</span>
                    </td>
                    <td>{m.unitsUnderLimit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mini">
              At the wall is into the pack ÷ {data.chargeEfficiency} (charging) ÷{" "}
              {data.adapterEfficiency} (adapter), both estimates. Each adapter is rated{" "}
              {data.adapterW} W.
            </p>
          </section>
          <Calculator data={data} />
          {data.findings.map((f) => (
            <section key={f.id} className="an-card finding">
              <h3>{f.title}</h3>
              <p>{f.text}</p>
            </section>
          ))}
          <section className="an-card">
            <h3>What is estimated, and what Dell does not publish</h3>
            <p>{data.estimateNote}</p>
            {data.notPublished.map((t) => (
              <p key={t}>Not published: {t}.</p>
            ))}
          </section>
          <section className="an-card">
            <h3>Where Dell's page disagrees with itself</h3>
            {data.conflicts.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

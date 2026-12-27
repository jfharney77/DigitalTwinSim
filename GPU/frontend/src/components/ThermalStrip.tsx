import type { ThermalInfo, WearLife } from "../types";

// DCI-001: the die's temperature over a long run of this kernel. A dark
// diagram like the die view: die and sink temperature against seconds, the
// throttle limit, and the clock factor underneath. Every number is from
// Summary.thermal; the scales are fixed by the run's own range.

const W = 360;
const H = 150;
const PAD = { l: 34, r: 8, t: 10, b: 50 };
const CLOCK_H = 26;

function years(l: WearLife): string {
  if (l.lifeYears == null) return "runaway";
  const y = l.lifeYears;
  return y >= 100 ? `${Math.round(y).toLocaleString()} y` : `${y.toFixed(y < 1 ? 2 : 1)} y`;
}

export function ThermalStrip({
  t,
  wear,
  onWear,
}: {
  t: ThermalInfo;
  wear?: boolean;
  onWear?: (on: boolean) => void;
}) {
  const s = t.samples;
  const top = Math.max(t.tThrottle + t.hysteresis, ...s.map((x) => x.tDie)) + 3;
  const bottom = Math.min(t.tAmbient, ...s.map((x) => x.tSink)) - 3;
  const plotH = H - PAD.t - PAD.b;
  const x = (sec: number) => PAD.l + ((W - PAD.l - PAD.r) * sec) / t.seconds;
  const y = (c: number) => PAD.t + (plotH * (top - c)) / (top - bottom);
  const cy = (f: number) => H - 16 - CLOCK_H * f;
  const line = (pick: (i: number) => number) =>
    s.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)},${pick(i).toFixed(1)}`).join(" ");
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((q) => Math.round(q * t.seconds));
  const throttledPct = Math.round(t.throttledFraction * 100);
  const leakShare = t.leakEnergyJoules / t.energyInJoules;
  return (
    <div className="an-panel thermal-panel" data-peak={t.peakTDie} data-throttled={t.throttledFraction}
      data-sustained={t.sustainedVsBurst}>
      <h2>Die temperature</h2>
      <svg
        className="thermal-strip"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Die temperature over ${t.seconds} seconds: peak ${t.peakTDie.toFixed(1)} C against a ${t.tThrottle} C limit; clock below full ${throttledPct}% of the time`}
      >
        <rect className="th-bg" x={0} y={0} width={W} height={H} rx={3} />
        <line className="th-limit" x1={PAD.l} x2={W - PAD.r} y1={y(t.tThrottle)} y2={y(t.tThrottle)} />
        <text className="th-label" x={W - PAD.r} y={y(t.tThrottle) - 3} textAnchor="end">
          limit {t.tThrottle} C
        </text>
        <text className="th-label" x={PAD.l - 4} y={y(top - 3) + 4} textAnchor="end">
          {Math.round(top - 3)}
        </text>
        <text className="th-label" x={PAD.l - 4} y={y(bottom + 3) + 4} textAnchor="end">
          {Math.round(bottom + 3)}
        </text>
        <path className="th-sink" d={line((i) => y(s[i].tSink))} />
        <path className="th-die" d={line((i) => y(s[i].tDie))} />
        <path className="th-clock" d={line((i) => cy(s[i].clock))} />
        {t.wear && (() => {
          // DCI-133: the damage rate on a log axis across the plot, faint.
          const logs = t.wear.sampleRates.map((r) => Math.log10(Math.max(r, 1e-12)));
          const lo = Math.min(...logs);
          const hi = Math.max(...logs, lo + 1);
          const wy = (v: number) => PAD.t + plotH * (1 - (v - lo) / (hi - lo));
          return <path className="th-wear" d={line((i) => wy(logs[i]))} />;
        })()}
        <text className="th-label" x={PAD.l - 4} y={cy(1) + 4} textAnchor="end">clk</text>
        {ticks.map((sec) => (
          <text key={sec} className="th-label" x={x(sec)} y={H - 3} textAnchor="middle">
            {sec}s
          </text>
        ))}
        <text className="th-key th-key-die" x={PAD.l + 30} y={PAD.t + 10}>die</text>
        <text className="th-key th-key-sink" x={PAD.l + 54} y={PAD.t + 10}>sink</text>
      </svg>
      <div className="stat th-peak">
        <span>peak die temperature</span>
        <span>{t.peakTDie.toFixed(1)} °C</span>
      </div>
      <div className="stat th-steady">
        <span>settles at full clock</span>
        <span>{t.steadyTDie == null ? "never: leakage outruns the cooler" : `${t.steadyTDie.toFixed(1)} °C`}</span>
      </div>
      <div className="stat th-throttled">
        <span>time below full clock</span>
        <span>{throttledPct}%</span>
      </div>
      <div className="stat th-sustained">
        <span>sustained against burst throughput</span>
        <span>{(t.sustainedVsBurst * 100).toFixed(1)}%</span>
      </div>
      <div className="stat">
        <span>heat that was leakage</span>
        <span>{(leakShare * 100).toFixed(1)}%</span>
      </div>
      {onWear && (
        <label className="wear-toggle">
          <input type="checkbox" checked={!!wear} onChange={(e) => onWear(e.target.checked)} />{" "}
          Price this run in years of silicon life
        </label>
      )}
      {t.wear && (
        <div className="wear-ledger" data-life={t.wear.lifeYearsAtRunRate}>
          <div className="stat wear-life">
            <span>life at this run's rate</span>
            <span>
              {t.wear.lifeYearsAtRunRate.toFixed(1)} years,{" "}
              {t.wear.mechanisms
                .map((m) => `${m.key} ${Math.round((t.wear!.damageByMechanism[m.key] ?? 0) * 100)}%`)
                .join(", ")}
            </span>
          </div>
          <div className="stat">
            <span>steady at clock {t.wear.lifeIfClock.map((l) => l.clock.toFixed(1)).join(" · ")}</span>
            <span>{t.wear.lifeIfClock.map(years).join(" · ")}</span>
          </div>
          <div className="stat">
            <span>steady at inlet {t.wear.lifeIfCoolant.map((l) => `${l.inletC.toFixed(0)}`).join(" · ")} °C</span>
            <span>{t.wear.lifeIfCoolant.map(years).join(" · ")}</span>
          </div>
          <ul className="mini wear-mechs">
            {t.wear.mechanisms.map((m) => (
              <li key={m.key}>
                {m.name} ({m.key}): Ea {m.eaEv} eV
                {m.voltExp ? `, voltage exponent ${m.voltExp}` : ""}
                {m.freqExp ? `, clock exponent ${m.freqExp}` : ""}
                {m.timeExp !== 1 ? `, time exponent ${m.timeExp.toFixed(3)}` : ""}, weight {m.weight}
                {m.estimated ? " (estimate)" : ""}
              </li>
            ))}
          </ul>
          <p className="mini">
            Relative lives under estimated constants, against {t.wear.designLifeYears} years at a
            compute-bound kernel's full clock ({t.wear.referenceTDie.toFixed(1)} °C at a{" "}
            {t.wear.referenceInletC} °C inlet). Not a prediction for any real part: the governor
            keeps the die out of the hottest states, real parts ship with guardbands sized for
            their boost tables, and NBTI recovery and short-wire immunity to electromigration
            are ignored, both on the cautious side. The faint line is the wear rate on a log
            axis.
          </p>
        </div>
      )}
      <p className="mini">
        Each point is one second of this kernel running back to back on the
        whole die, lanes busy {Math.round(t.dutyCompute * 100)}% of the time and
        memory {Math.round(t.dutyMemory * 100)}%. The trace above is one kernel:
        it lasts microseconds, far too short to warm the die. Die and package
        respond in about {t.tauDieS.toFixed(1)} s, the {t.cooling === "liquid" ? "cold plate" : "heatsink"} in
        about {t.tauSinkS.toFixed(0)} s, from {t.tAmbient} °C {t.cooling === "liquid" ? "coolant" : "air"}.
        Every thermal constant is an estimate (README); the energy books close
        to {Math.abs(t.balanceError).toExponential(0)}.
      </p>
    </div>
  );
}

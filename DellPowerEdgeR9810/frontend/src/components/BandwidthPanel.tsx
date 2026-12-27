import type { BandwidthResponse } from "../types";
import { bar, describe, gbs, load, percent, polyline, saturationSentence, scale } from "../bandwidthChart";

// Bandwidth per core and loaded latency (DCI-385). Every number is read from
// GET /api/bandwidth; the bars follow the trace cursor.

const TRACK = 400;
const W = 520;
const H = 250;
const BOX = { left: 52, right: W - 20, top: 14, bottom: H - 42 };

export function BandwidthPanel({ data, stepIndex }: { data: BandwidthResponse; stepIndex: number }) {
  const step = data.steps[Math.min(stepIndex, data.steps.length - 1)];
  const demand = step ? step.memoryDemandGbs : 0;
  const maxPeak = Math.max(...data.machines.map((m) => m.peakGbs));
  const s = scale(data.curve, BOX);
  const [r9810] = data.machines;
  return (
    <section className="an-card bandwidth-panel">
      <h2>Memory bandwidth per core</h2>
      <p className="bandwidth-verdict">{data.verdict}</p>
      <div
        className="bandwidth-bars"
        role="img"
        aria-label={`Peak memory bandwidth and the workload's traffic. ${describe(data.machines, demand, data.etaPercent)}.`}
      >
        {data.machines.map((m) => {
          const b = bar(m, demand, maxPeak, TRACK);
          return (
            <div className="bandwidth-row" key={m.id} data-machine={m.id}>
              <div className="bandwidth-name">
                {m.label}
                {m.status === "announced" ? " (announced for 2027)" : ""}
              </div>
              <svg viewBox={`0 0 ${TRACK} 22`} preserveAspectRatio="none" aria-hidden="true">
                <rect className="bandwidth-peak" x={0} y={3} width={b.peak} height={16} />
                <rect
                  className={`bandwidth-demand bandwidth-${m.id}`}
                  x={0}
                  y={3}
                  width={b.demand}
                  height={16}
                />
                <line className="bandwidth-ceiling" x1={b.sustained} x2={b.sustained} y1={0} y2={22} />
              </svg>
              <div className="mini">
                {gbs(m.peakGbs)} peak, {m.perCoreGbs.toFixed(2)} GB/s for each of {m.cores} cores.{" "}
                {demand > 0
                  ? `Workload ${gbs(demand)}, ${percent(load(m, demand, data.etaPercent))} of the sustained ceiling (estimate).`
                  : "No workload traffic at this step."}
              </div>
            </div>
          );
        })}
        <div className="mini bandwidth-legend">
          <i className="bandwidth-key bandwidth-key-peak" aria-hidden="true" /> peak
          <i className="bandwidth-key bandwidth-key-demand" aria-hidden="true" /> workload traffic
          <i className="bandwidth-key bandwidth-key-ceiling" aria-hidden="true" /> sustained ceiling,{" "}
          {data.etaPercent}% of peak (estimate)
        </div>
      </div>
      <div className="bandwidth-readout" aria-live="polite">
        {data.machines.map((m) => (
          <div key={m.id}>
            <div className="stat" data-machine={m.id}>
              <span>
                {m.label}, the trace's {data.threads} threads (estimate)
              </span>
              <span>
                {percent(m.utilisation)}, {m.loadedLatencyNs.toFixed(1)} ns
              </span>
            </div>
            <div className="stat">
              <span>
                {m.label}, a thread on all {m.cores} cores (estimate)
              </span>
              <span>
                {percent(m.allCoresUtilisation)}, {m.allCoresLatencyNs.toFixed(1)} ns
              </span>
            </div>
          </div>
        ))}
      </div>
      <svg
        className="bandwidth-curve"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Estimated loaded latency against memory load. ${data.machines
          .map((m) => `${m.label}: ${percent(m.utilisation)} load, ${m.loadedLatencyNs.toFixed(1)} nanoseconds`)
          .join("; ")}. Idle latency ${data.idleLatencyNs} nanoseconds.`}
      >
        {s.yTicks.map((t) => (
          <text key={`y${t}`} x={BOX.left - 8} y={s.y(t) + 4} textAnchor="end">
            {t}
          </text>
        ))}
        {s.xTicks.map((t) => (
          <text key={`x${t}`} x={s.x(t)} y={BOX.bottom + 18} textAnchor="middle">
            {t}%
          </text>
        ))}
        <text x={(BOX.left + BOX.right) / 2} y={H - 6} textAnchor="middle">
          load, share of the sustained ceiling
        </text>
        <text transform={`translate(12 ${(BOX.top + BOX.bottom) / 2}) rotate(-90)`} textAnchor="middle">
          loaded latency, ns (estimate)
        </text>
        <polyline points={polyline(data.curve, s)} />
        {data.machines.map((m) => {
          const cx = s.x(m.utilisation * 100);
          const cy = s.y(m.loadedLatencyNs);
          return (
            <g key={m.id} className={`bandwidth-point bandwidth-${m.id}`}>
              <circle cx={cx} cy={cy} r={5} />
              {/* The curve climbs to the right, so the right-hand label sits below it. */}
              {m.id === "r9810" ? (
                <text x={cx} y={cy - 12} textAnchor="middle">
                  R9810 {Math.round(m.loadedLatencyNs)} ns
                </text>
              ) : (
                <text x={cx + 10} y={cy + 18} textAnchor="start">
                  R770 {Math.round(m.loadedLatencyNs)} ns
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <p className="bandwidth-saturation">
        {saturationSentence(data.saturation, data.accessesPerThreadM)}
      </p>
      <details className="bandwidth-sums">
        <summary>Show the sums</summary>
        <table>
          <tbody>
            {data.sums.map((row) => (
              <tr key={row.label}>
                <th scope="row">{row.label}</th>
                <td>{row.expression}</td>
                <td>{row.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini">
          Estimates used: sustained share of peak {data.etaPercent}%, idle latency{" "}
          {data.idleLatencyNs} ns, service scale {data.serviceNs} ns, {data.lineBytes} bytes of
          traffic per access. On Intel's {data.familyCores}-core part the same bus is{" "}
          {data.familyPerCoreGbs.toFixed(2)} GB/s a core; Dell states up to {r9810.cores} cores
          for the R9810.
        </div>
      </details>
      <div className="mini">{data.demandNote}</div>
      <div className="mini">{data.moduleNote}</div>
      <div className="mini">{data.note}</div>
    </section>
  );
}

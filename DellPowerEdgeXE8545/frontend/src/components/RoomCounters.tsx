import type { RoomState, Verdict } from "../types";

const STATUS: Record<Verdict["status"], string> = {
  "in-support": "in support",
  warning: "in support, iDRAC warns",
  "out-of-support": "out of support",
};

const fmt = (c: number) => (Math.round(c * 100) / 100).toString();

// The room thermometer: 10 to 45 °C, the ceiling as a filled bar and the
// inlet as a mark. Past the ceiling the bar turns to the warning colour.
function Thermometer({ v }: { v: Verdict }) {
  const lo = 10;
  const hi = 45;
  const pct = (c: number) => ((Math.min(hi, Math.max(lo, c)) - lo) / (hi - lo)) * 100;
  return (
    <div
      className="thermo"
      role="img"
      aria-label={`ceiling ${fmt(v.ceilingC)} °C, inlet ${v.build.inletC} °C`}
    >
      <div className="thermo-track">
        <div className={v.inSupport ? "thermo-fill" : "thermo-fill over"} style={{ width: `${pct(v.ceilingC)}%` }} />
        <span className="thermo-mark" style={{ left: `${pct(v.build.inletC)}%` }}>
          inlet
        </span>
      </div>
    </div>
  );
}

function ceilingText(v: Verdict): string {
  const slope = v.slopeAssumed ? ", the twin's assumed slope" : "";
  return `${fmt(v.ceilingC)} °C, set by ${v.ceilingSetBy}${slope}`;
}

// One verdict: the ceiling, where the inlet stands, iDRAC, memory and watts.
export function VerdictBody({ verdict: v, title }: { verdict: Verdict; title?: string }) {
  return (
    <div className={`build-verdict status-${v.status}`}>
      {title && <h3>{title}</h3>}
      <p className={v.inSupport ? "verdict ok" : "verdict refused"}>
        <strong className="room-limit">{ceilingText(v)}</strong>
        {` · at ${v.build.inletC} °C: ${STATUS[v.status]}`}
      </p>
      <Thermometer v={v} />
      <table className="cells">
        <tbody>
          <tr>
            <td>GPU memory</td>
            <td>{v.gpuMemoryGb} GB</td>
          </tr>
          <tr>
            <td>Margin</td>
            <td>{fmt(v.marginC)} °C</td>
          </tr>
          <tr>
            <td>iDRAC warns from</td>
            <td>{v.warningC} °C</td>
          </tr>
          <tr>
            <td>GPU heat at TDP</td>
            <td>{v.gpuWatts.toLocaleString("en-US")} W</td>
          </tr>
        </tbody>
      </table>
      {v.gpusMayLowerPower && (
        <p className="mini may-lower">Dell: &quot;It is possible the GPUs may lower power consumption&quot;.</p>
      )}
    </div>
  );
}

export function RoomCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: RoomState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      {state ? (
        <>
          <p className="mini hall">
            Hall inlet {state.inletC} °C at {state.altitudeM.toLocaleString("en-US")} m
          </p>
          <VerdictBody verdict={state.forty} title="40 GB build" />
          <VerdictBody verdict={state.eighty} title="80 GB build" />
        </>
      ) : (
        "—"
      )}
      <div className="mini">Ceilings are Dell&apos;s Table 33 and ASHRAE A2 (Technical Guide Rev. A02).</div>
    </div>
  );
}

export function VerdictPanel({ verdict: v }: { verdict: Verdict }) {
  return (
    <section className="an-panel verdict-panel">
      <h2>Your build, by Dell&apos;s tables</h2>
      <VerdictBody verdict={v} />
      {v.ceilingNote && <p className="mini">Table 33: &quot;{v.ceilingNote}&quot;.</p>}
      <p className="mini other-gpu">
        The other module here: {v.otherMemoryGb} GB of GPU memory, ceiling {fmt(v.otherCeilingC)} °C.
      </p>
      <p className="mini">
        {v.cpuLabel} x2: {v.cpuCores} cores, {v.cpuWatts} W. About {v.systemWatts.toLocaleString("en-US")} W at full
        load (GPU and CPU at TDP, the rest the twin&apos;s estimate)
        {v.exceedsOnePsu ? ": more than one 2,400 W supply carries." : "."}
      </p>
      {v.slopeAssumed && (
        <p className="mini">
          Dell prints the altitude slope (1 °C per 300 m above 900 m) for ASHRAE A2 only; the twin applies it to the
          28 °C limit too.
        </p>
      )}
    </section>
  );
}

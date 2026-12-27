import type { Arithmetic } from "../types";
import { BuildsTable } from "./BuildsTable";

const n = (x: number) => x.toLocaleString("en-US");

// What stands behind the trace: the two optics ceilings and what they imply
// for the rest of the box, Dell's two power figures, the forwarding
// arithmetic and the buffer. Every number comes from the backend's
// arithmetic block; each estimate is shown with its assumption.
export function BudgetCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  const p = a.power;
  const f = a.forwarding;
  // The band: 0 to the maximum on a 520-unit track.
  const W = 520;
  const x = (watts: number) => 20 + (watts / p.maxWatts) * W;
  return (
    <div className="an-card budget-card">
      <h2>Optics, power and forwarding</h2>

      <BuildsTable builds={a.builds} current={a.buildId} />

      <h3>Every port at its ceiling</h3>
      <div className="budget-scroll">
        <table className="ceiling-table">
          <thead>
            <tr>
              <th>Faceplate</th>
              <th>Sum</th>
              <th>Optics</th>
              <th>Share of {n(p.maxWatts)} W</th>
              <th>Chassis without optics (estimate)</th>
              <th className="src">Note</th>
            </tr>
          </thead>
          <tbody>
            {a.ceilings.map((c) => (
              <tr key={c.id}>
                <td>{c.name}</td>
                <td>{c.sum}</td>
                <td>{c.opticsWatts} W</td>
                <td>{c.shareOfMaxPercent}%</td>
                <td>about {n(c.chassisEstimateWatts)} W</td>
                <td className="src">{c.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The two ceilings are Dell's sentences, quoted and not re-read: up to{" "}
        {a.allPortWatts} W in all {a.qsfpDdPorts} ports, up to {a.highPowerPorts} ports
        of {a.highPowerWatts} W on I/O-to-PSU airflow. The sums are the twin's.
        Chassis without optics: {a.chassisAssumption} {a.whichFourPorts}{" "}
        {a.reverseThreshold}
      </p>

      <h3>Power: two figures and no split</h3>
      <svg
        className="power-band"
        viewBox={`0 0 ${W + 40} 96`}
        role="img"
        aria-label={`Power draw from ${p.typicalWatts} watts typical to ${p.maxWatts} watts maximum, with this build's ${a.opticsWatts} watts of optics drawn to the same scale`}
      >
        <rect className="band-track" x={20} y={24} width={W} height={18} rx={3} />
        <rect
          className="band-fill"
          x={x(p.typicalWatts)}
          y={24}
          width={x(p.maxWatts) - x(p.typicalWatts)}
          height={18}
          rx={3}
        />
        <text x={x(p.typicalWatts)} y={16} textAnchor="middle">
          {p.typicalWatts} W typical
        </text>
        <text x={x(p.maxWatts)} y={16} textAnchor="end">
          {n(p.maxWatts)} W maximum
        </text>
        <rect className="band-optics" x={20} y={54} width={x(a.opticsWatts) - 20} height={10} rx={3} />
        <text className="band-note" x={x(a.opticsWatts) + 8} y={63}>
          {a.opticsWatts} W: this build's optics, to the same scale
        </text>
        <text className="band-note" x={20} y={86}>
          0 W
        </text>
        <text className="band-note" x={x(p.maxWatts)} y={86} textAnchor="end">
          {p.headroomWatts} W between typical and maximum, not split by Dell
        </text>
      </svg>
      <dl className="budget-figures">
        <div>
          <dt>Supplies</dt>
          <dd>{p.supplies}, 1+1 on 200 to 240 V</dd>
        </div>
        <div>
          <dt>Fan modules</dt>
          <dd>
            {p.fans}, {p.fansNeeded}+1
          </dd>
        </div>
        <div>
          <dt>{n(p.maxWatts)} W as heat (computed)</dt>
          <dd>{n(p.computedBtuPerHour)} BTU/h</dd>
        </div>
        <div>
          <dt>{n(p.maxWatts)} W at 200 V / 100 V (computed)</dt>
          <dd>
            {p.computedAmpsAt200.toFixed(2)} A / {p.computedAmpsAt100.toFixed(2)} A
          </dd>
        </div>
      </dl>
      <p className="mini">
        {p.provenance} On 100 to 127 V the same sheet calls the supplies
        non-redundant, and it gives no wattage for one supply. The currents
        and the heat are arithmetic on {n(p.maxWatts)} W with no power
        factor assumed. The twin puts no chassis wattage on a trace step.
      </p>

      <h3>Forwarding: {f.publishedBpps} Bpps against 32 ports of 400 GbE</h3>
      <div className="budget-scroll">
        <table className="forwarding-table">
          <thead>
            <tr>
              <th>If {f.publishedBpps} Bpps counts</th>
              <th>Share per port</th>
              <th>Line rate holds from (estimate)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>one direction</td>
              <td>{f.ppsPerPortMpps} Mpps</td>
              <td>about {Math.round(f.lineRateFloorBytes)}-byte frames</td>
            </tr>
            <tr>
              <td>both directions</td>
              <td>{f.ppsPerPortBothWaysMpps} Mpps</td>
              <td>about {Math.round(f.lineRateFloorBothWaysBytes)}-byte frames</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="mini">
        {f.assumption} A 400 GbE port sends 400e9 / ((L + 20) × 8) frames a
        second at L bytes a frame. At 64 bytes that is{" "}
        {Math.round(f.minFramePortMpps)} Mpps a port and {f.minFrameBoxBpps.toFixed(1)} Bpps
        for the box. The port sum, {n(a.portSumGbps)} Gb/s one way, is Dell's{" "}
        {a.publishedCapacityGbps / 1000} Tbps. Dell's pages do not say how the{" "}
        {f.publishedBpps} is counted.
      </p>

      <h3>Buffer</h3>
      <dl className="budget-figures">
        <div>
          <dt>Packet buffer (Dell)</dt>
          <dd>{a.bufferMb} MB</dd>
        </div>
        <div>
          <dt>Even share over {a.qsfpDdPorts} ports</dt>
          <dd className="buffer-share">{a.bufferPerPortMb.toFixed(3)} MB</dd>
        </div>
        <div>
          <dt>Time a 400 GbE port takes to drain it</dt>
          <dd>{a.bufferPerPortUs.toFixed(1)} µs</dd>
        </div>
      </dl>
      <p className="mini">
        The share is arithmetic: {a.bufferMb} MB / {a.qsfpDdPorts} ports, in
        decimal megabytes. The real buffer is shared, so one busy port can
        take more than its share.
      </p>
    </div>
  );
}

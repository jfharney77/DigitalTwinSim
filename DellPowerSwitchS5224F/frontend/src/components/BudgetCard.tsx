import type { Arithmetic } from "../types";
import { BuildsTable } from "./BuildsTable";

const n = (x: number) => x.toLocaleString("en-US");

// What the faceplate sum leaves out: the buffer behind each port, the power
// the switch draws, and the three forwarding rates Dell prints for it.
// Every number comes from the backend's arithmetic block.
export function BudgetCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  const p = a.power;
  // The band: 0 to the maximum on a 520-unit track.
  const W = 520;
  const x = (watts: number) => 20 + (watts / p.maxWatts) * W;
  return (
    <div className="an-card budget-card">
      <h2>Buffer, power and the builds</h2>

      <BuildsTable builds={a.builds} current={a.buildId} />

      <h3>Buffer behind each server port</h3>
      <dl className="budget-figures">
        <div>
          <dt>Packet buffer (Dell)</dt>
          <dd>{a.bufferMb} MB</dd>
        </div>
        <div>
          <dt>Even share over {a.sfp28Ports} server ports</dt>
          <dd className="buffer-share">{a.bufferPerPortMb.toFixed(2)} MB</dd>
        </div>
        <div>
          <dt>Time a 25 GbE port takes to drain it</dt>
          <dd>{a.bufferPerPortMs.toFixed(2)} ms</dd>
        </div>
        <div>
          <dt>Four uplinks into one server port fill it in</dt>
          <dd>{Math.round(a.uplinkBurstFillUs)} µs</dd>
        </div>
      </dl>
      <p className="mini">
        The share is arithmetic: {a.bufferMb} MB / {a.sfp28Ports} ports, in
        decimal megabytes. The real buffer is shared, so one busy port can
        take more than its share and the others then have less. The
        PhysicsFabric app works that through under Buffer sharing. Flow
        control and a sender backing off are not modelled here.
      </p>

      <h3>Power: two figures and no split</h3>
      <svg
        className="power-band"
        viewBox={`0 0 ${W + 40} 70`}
        role="img"
        aria-label={`Power draw from ${p.typicalWatts} watts typical to ${p.maxWatts} watts maximum`}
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
          {p.maxWatts} W maximum
        </text>
        <text className="band-note" x={20} y={60}>
          0 W
        </text>
        <text className="band-note" x={(x(p.typicalWatts) + x(p.maxWatts)) / 2} y={60} textAnchor="middle">
          {p.headroomWatts} W: optics, fans, traffic (not split by Dell)
        </text>
      </svg>
      <dl className="budget-figures">
        <div>
          <dt>Maximum current at 110 VAC (sheet)</dt>
          <dd>{p.ampsAt110} A</dd>
        </div>
        <div>
          <dt>Maximum current at 220 VAC (sheet)</dt>
          <dd>{p.ampsAt220} A</dd>
        </div>
        <div>
          <dt>Maximum heat (sheet)</dt>
          <dd>{n(p.btuPerHour)} BTU/h</dd>
        </div>
      </dl>
      <p className="mini">
        {p.provenance} For comparison, {p.maxWatts} W is{" "}
        {p.computedAmpsAt110.toFixed(2)} A at 110 V, {p.computedAmpsAt220.toFixed(2)} A
        at 220 V and {n(p.computedBtuPerHour)} BTU/h by arithmetic. The twin puts
        no wattage on a trace step and assumes no per-optic figure.
      </p>

      <h3>Forwarding rate: three Dell figures</h3>
      <div className="budget-scroll">
        <table className="forwarding-table">
          <thead>
            <tr>
              <th>As printed</th>
              <th>In Mpps</th>
              <th className="src">Where</th>
            </tr>
          </thead>
          <tbody>
            {a.forwardingFigures.map((f) => (
              <tr key={f.mpps}>
                <td>{f.printed}</td>
                <td>{n(f.mpps)}</td>
                <td className="src">{f.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The twin does not pick one. By its own arithmetic, the port sum of{" "}
        {n(a.portSumGbps)} Gb/s in minimum-size frames is {n(Math.round(a.lineRateMpps))} Mpps,
        which is none of the three. Dell also lists a switching capacity of{" "}
        {a.publishedCapacityGbps / 1000} Tbps against that {n(a.portSumGbps)} Gb/s port sum
        ({n(2 * a.portSumGbps)} counting both directions).
      </p>
    </div>
  );
}
